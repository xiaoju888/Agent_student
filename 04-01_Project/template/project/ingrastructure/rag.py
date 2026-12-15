"""
milvus lite 企业知识库 ：指标口径、业务规则、归因手册、表结构....
编写顺序：嵌入之后，LLM提示词之前
    1.读取data下面的.md 按照二级标题切块
    2.把schema_text生成的表结构也写入知识库
    3.milvus lite 建集合、写入、加载、检索
    4.milvus异常时自动降级为关键词搜索，保证知识问答不中断


"""

import logging
import re
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from pymilvus import DataType,MilvusClient
#从当前包的config配置文件导入一系列全局常量和工具函数
from .config import(
COLLECTION_NAME,
EMBEDDING_DIM,
KNOWLEDGE_DIR,
TOP_K,
ensure_dirs,
milvus_fallback_uri,
milvus_url
)

from .db import schema_text
from .embeddings import  HashingEmbeddings

LOGGER = logging.getLogger(__name__)

#2.定义文件和文档类型的映射字典 不同md文件 对应不同业务分类标签 后面检索的时候可以按照kind标签做加分重拍
KIND_BY_FILE={
    "metrics.md":"指标口径",
    "business_rules.md":"业务规则",
    "analysis_playbook.md":"归因分析",
    "faq.md":"FAQ",
    "sql_examples.md":"SQL 示例"
}
#定义内部工具函数 怕答案插入的路径字符串是否全部是ASCII字符
def _ascii_path(value:str)->bool:
    try:
        value.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False

#使用dataclass定义知识块实体，每一个切块之后的文档及时一个chunk
@dataclass
class KnowledgeChunk:
    text: str
    source:str
    section:str
    kind:str
    score:float=0.0

#定义加载文档函数：读取md文件+动态表结构文本，切分之后返回知识块列表
def load_documents()->list[KnowledgeChunk]:
    documents:list[KnowledgeChunk]=[]
    if KNOWLEDGE_DIR.exists():
        for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
            content = path.read_text(encoding="utf-8").strip()
            if not content:
                continue
            kind = KIND_BY_FILE.get(path.name, "知识")
            parts = re.split(r"(?m)^##", content)
            intro = parts[0].strip()
            if intro:
                title_match = re.search(r"(?m)^#\s+(.+)$", intro)
                seaction = title_match.group(1).strip() if title_match else path.stem
                documents.append(
                    KnowledgeChunk(text=intro,source=path.name,section=seaction,kind=kind)
                )
            for part in parts[1:]:
                lines = part.strip().splitlines()
                if not lines:
                    continue
                section = lines[0].strip()
                body = "\n".join(lines[1:]).strip()
                if not body:
                    continue
                documents.append(
                    KnowledgeChunk(
                        text=f"##{section}\n{body}",
                        source=path.name,
                        section=section,
                        kind=kind
                    )
                )
    try:
        schema_blocks = _schema_blocks(schema_text())
        for index, block in enumerate(schema_blocks):
            documents.append(
                KnowledgeChunk(
                    text=block,
                    source="schema",
                    section=f"数据库结构与口径 {index + 1}",
                    kind="数据结构"
                )
            )
    except Exception as exc:
        LOGGER.warning("schema资料生成失败！！1知识库仅使用 markdown：%s",exc)
    return documents
#内部函数 把上一整段表结构文本 按照表明、业务口径、mysql提示 切分成小块
def _schema_blocks(text:str)->list[str]:
    blocks:list[str]=[]
    current:list[str]=[]
    for line in (text or "").splitlines():
        if (line.startswith("表名：") or line.startswith("业务口径：") or line.startswith("MYSQL提示：")):
            if current:
                blocks.append("\n".join(current).strip())
            current=[line]
        elif current:
            current.append(line)
    if current:
        blocks.append("\n".join(current).strip())
    return [block for block in blocks if block]

#zz知识库朱磊
class KnowledgeBase:
    def __init__(self)->None:
        ensure_dirs()
        self.embeddings = HashingEmbeddings(EMBEDDING_DIM)
        self.client:MilvusClient | None=None
        self.uri=""
        self.degraded=False
        self._docs_cache:list[KnowledgeChunk]=[]
        self._lock=threading.RLock()
        self._connect()

    #定义内部方法 connect 尝试连接主、备用milvus 处理window中文路径问题
    def _connect(self)->None:
        preferred = milvus_url()
        fallback = milvus_fallback_uri()
        candidates = [preferred]
        if fallback !=preferred:
            candidates.append(fallback)
        if (sys.platform == "win32" and not _ascii_path(preferred) and _ascii_path(fallback)):
            LOGGER.warning("windows 中文路径 不适合milvus lite  改用ASCII存储 ：%s",fallback)
            candidates = [fallback, preferred]
        last_error:Exception |None=None
        for uri in candidates:
            try:
                Path(uri).expanduser().parent.mkdir(parents=True, exist_ok=True)
                client = MilvusClient(uri=uri)
                self.client = client
                self.uri = uri
                self.degraded = False
                self._prepare_collection()
                return
            except Exception as exc:
                last_error = exc
                self.client=None
                LOGGER.warning("milvus lite 打开失败（%s）:%s",uri,exc)
        self.degraded = True
        LOGGER.error("milvus lite不可用 知识检索讲使用关键词兜底：%s",last_error)
    def _prepare_collection(self)->None:
        if not self.client:
            return
        with self._lock:
            has_collection = bool(self.client.has_collection(COLLECTION_NAME))
            if has_collection and self._dimension_mismatch():
                LOGGER.warning("知识库向量维度不配，正在重建集合！！！")
                self.client.drop_collection(COLLECTION_NAME)
                has_collection = False
            if not has_collection:
                self._create_collection()
                self.build()
                return
            try:
                self.client.load_collection(COLLECTION_NAME)
            except Exception as exc:
                LOGGER.warning("加载milvus集合失败：%s",exc)
            if self.count()==0:
                self.build()
    #定义函数，加成呢已有集合的向量维度是否和配置的不一致
    def _dimension_mismatch(self)->bool:
        if not self.client:
            return False
        try:
            desc = self.client.describe_collection(COLLECTION_NAME)
            for field_info in desc.get("fields", []):
                if field_info.get("name") == "vector":
                    params = field_info.get("params") or {}
                    dim = params.get("dim") or field_info.get("dim")
                    return bool(dim and int(dim) != EMBEDDING_DIM)
        except Exception :
            return False
        return False

    #定义创建集合方法 尝试多种索引类型 创建schema 兜底简易创建接口
    def _create_collection(self)->None:
        if not self.client:
            raise RuntimeError("milvus 客户端未初始化！！！")
        last_error:Exception |None=None
        for index_type in("AUTOINDEX","FLAT","IP"):
            try:
                schema = self.client.create_schema(auto_id=False, enable_dynamic_field=False)
                schema.add_field("id", DataType.INT64, is_primary=True)
                schema.add_field("vector", DataType.FLOAT_VECTOR, dim=EMBEDDING_DIM)
                schema.add_field("text", DataType.VARCHAR, max_length=65535)
                schema.add_field("source", DataType.VARCHAR, max_length=512)
                schema.add_field("section", DataType.VARCHAR, max_length=512)
                schema.add_field("kind", DataType.VARCHAR, max_length=128)
                index_params = self.client.prepare_index_params()

                index_params.add_index(
                    field_name="vector",
                    index_type=index_type,
                    metric_type="COSINE" if index_type != "IP" else "IP"
                )
                self.client.create_collection(
                    COLLECTION_NAME,
                    schema=schema,
                    index_params=index_params,
                )
                return
            except Exception as exc:
                last_error = exc
                LOGGER.warning("创建milvus集合失败  （%s）：%s",index_type,exc)
        try:
            self.client.create_collection(
                COLLECTION_NAME,
                dimension=EMBEDDING_DIM,
                metric_type="COSINE",
                auto_id=False,
            )
            return
        except Exception as exc:
            raise RuntimeError(f"无法创建 milvus集合：{last_error or exc} ") from exc

    #定义方法：全量重建知识库错因，读取文档、向量化、批量插入milvus
    def build(self)->None:
        if not self.client:
            self._docs_cache=load_documents()
            return len(self._docs_cache)
        with self._lock:
            documents=load_documents()
            if not documents:
                raise RuntimeError("没有可写入知识库文档！！！")
            if self.client.has_collection(COLLECTION_NAME):
                self.client.drop_collection(COLLECTION_NAME)
            self._create_collection()
            rows=[]
            for index,doc in enumerate(documents):
                rows.append({
                        "id":index+1,
                        "vector":self.embeddings.embed_query(doc.text),
                        "text":doc.text[:65000],
                        "source":doc.source[:500],
                        "section":doc.section[:500],
                        "kind":doc.kind[:120],
                    }
                )
            #分批插入 每一批100条，防止一次性插入数据太大 内存爆掉
            for start in range(0,len(rows),100):
                self.client.insert(COLLECTION_NAME,rows[start:start+100])
            self.client.flush(COLLECTION_NAME)
            self.client.load_collection(COLLECTION_NAME)
            self._docs_cache=documents
            LOGGER.info("milvs知识库构建完成：%s 个片段",len(rows))
            return len(rows)

    #定义内部关键词沟底函数 milvus 挂了的时候 用token重合度打分召回
    def _keyword_search(self,query:str,top_k:int)->list[KnowledgeChunk]:
        docs = self._docs_cache or load_documents()
        self._docs_cache=docs
        query_tokens = set(self.embeddings._tokens(query))
        scored: list[KnowledgeChunk]=[]
        for doc in docs:
            doc_token = set(self.embeddings._tokens(doc.text + " " + doc.section))
            overlap = len(query_tokens & doc_token)
            score = overlap / max(1, len(query_tokens))
            if doc.section and doc.section in query:
                score+=0.4
            scored.append(
                KnowledgeChunk(
                    text=doc.text,
                    source=doc.source,
                    section=doc.section,
                    kind=doc.kind,
                    score=score,
                )
            )
        return self._rerank(query,scored,top_k)

    #定义重拍函数 向量检索 、关键词检索拿到结果之后，基于业务规则 二次加分、去重、截断
    def _rerank(self,query:str,chunks:list[KnowledgeChunk],top_k:int)->list[KnowledgeChunk]:
        query_lower = (query or "").lower()
        for chunk in chunks:
            text = (chunk.text + " " + chunk.section).lower()
            if any(word in query_lower for word in ("退款率","退款","退货")):
                if "退货" in text:
                    chunk.score+=0.16
            if any(word in query_lower for word in ("为什么","原因","归因","增长","下滑")):
                if chunk.kind=="归因分析" or "归因" in text:
                    chunk.score+=0.3
            if any(word in query_lower for word in("审批","权限","导出","敏感","脱敏")):
                if chunk.kind=="业务规则" or "审批" in text or "pii" in text:
                    chunk.score+=0.16
            if any(word in query_lower for word in("怎么算","口径","定义","计算","公式")):
                if chunk.kind=="指标口径":
                    chunk.score+=0.2
            if any(word in query_lower for word in ("销售","订单","客户","商品","库存","目标","区域","渠道","趋势","客单价")):
                if chunk.kind in{"SQL示例","数据结构","指标口径"}:
                    chunk.score+=0.14
        chunks.sort(key=lambda item:item.score, reverse=True)
        deduped:list[KnowledgeChunk]=[]
        seen:set[tuple[str,str,str]]=set()
        for chunk in chunks:
            key = (chunk.source, chunk.section, chunk.text[:120])
            if key in seen:
                continue
            seen.add(key)
            deduped.append(chunk)
            if len(deduped)>=top_k:
                break
        return deduped

    #定义函数：对外检索入口 上层rag调用这个方法 优先用向量检索 失败自动剪辑关键词
    def search(self,query:str,top_k:int=TOP_K)->list[KnowledgeChunk]:
        query = (query or "").strip()
        if not query:
            return []
        if self.client:
            try:
                with self._lock:
                    self.client.load_collection(COLLECTION_NAME)
                    hits = self.client.search(collection_name=COLLECTION_NAME,
                                                data=[self.embeddings.embed_query(query)], limit=max(top_k * 3, 8),
                                                output_fields=["text", "source", "section", "kind"],
                                                search_params={"metric_type": "COSINE"})
                chunks:list[KnowledgeChunk]=[]
                for hit in (hits[0] if hits else []):
                    entity = hit.get("entity") if isinstance(hit, dict) else None
                    if not entity:
                        continue
                    chunks.append(KnowledgeChunk(
                        text=str(entity.get("text") or ""),
                        source=str(entity.get("source") or ""),
                        section=str(entity.get("section") or ""),
                        kind=str(entity.get("kind") or ""),
                        score=float(hit.get("distance") or hit.get("score") or 0.0),
                    ))
                if chunks:
                    return self._rerank(query,chunks,top_k)
            except Exception as exc:
                LOGGER.warning("Milvus 加锁失败，使用关键词兜底：%s",exc)
        return  self._keyword_search(query,top_k)

    #定义方法：获取知识库里面文档总条数
    def count(self)->int:
        if not self.client:
            return len(self._docs_cache or load_documents())
        try:
            stats = self.client.get_collection_stats(COLLECTION_NAME)

            return int(stats.get("row_count") or 0)
        except Exception:
            return 0
    #定义close方法 关闭milvus连接 释放资源
    def close(self)->None:
        with self._lock:
            if self.client:
                try:
                    self.client.close()
                except Exception:
                    pass
                self.client = None
#定义全局单例变量 存放唯一知识库实例
_KB:KnowledgeBase |None=None
_KB_LOCK=threading.Lock()


#定义方法 获取知识库单例的工厂函数 上层代码统一调用这个 拿实例
def get_knowledge_base()->KnowledgeBase:
    global _KB
    if _KB is None:
        with _KB_LOCK:
            if _KB is None:
                _KB = KnowledgeBase()
    return _KB

#定义关闭知识库的单例函数 程序退出的时候调用
def close_knowledge_base()->None:
    global _KB
    with _KB_LOCK:
        if _KB is None:
            _KB.close()
            _KB = None
