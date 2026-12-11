#需求：中文RAG知识库
#1.读取本地文档
#2.递归文本分块 重叠窗口 解决上下文嗯割裂
#3.bge中文生成768维向量
#4.qdrant存储向量+原文+来源文件名+页码元数据
#5.支持元数据过滤检索 只查某一份文档
#6.相似度检测+输出引用溯源
#7.集合重建、批量写入、删除、统计信息全套封装
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

from qdrant_client import QdrantClient
from qdrant_client.models  import Distance,VectorParams,PointStruct,Filter,FieldCondition,MatchValue

from sentence_transformers import SentenceTransformer
import os

#1.配置袁姐
#定义向量集合的名字
COLLECTION_NAME="knowledge_base"
#模型输出向量维度
VECTOR_DIM=512
#本地模型存放路径
EMBED_MODEL_NAME="../model/bge-small-zh-v1.5"
#文档目录
DOC_FOLDER="./docs"
#每一块大小
CHUNK_SIZE=60
CHUNK_OVERLAP=10

#1.创建qdrant客户端实例
client = QdrantClient(host="localhost",port=6333)
print("===加载BGE中文向量模型===========")
#2.加载中文模型到内存中
embed_model = SentenceTransformer(EMBED_MODEL_NAME)

#3.定义函数 创建或者重建向量集合
def create_collection():
    #1.判断当前qdrant服务中是否已经存在同名集合
    if client.collection_exists(COLLECTION_NAME):
        #如果集合存在 直接删除
        client.delete_collection(COLLECTION_NAME)
    #调用接口新建向量集合
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=VECTOR_DIM,
            distance=Distance.COSINE
        )
    )
    print(f"集合：{COLLECTION_NAME} 创建成功！！！   ")

#4.定义华东窗口分隔函数  接收完整的长文本 返回切号的文本块列表
def split_text(text:str):
    chunks=[]
    start=0
    while start<len(text):
        end = start + CHUNK_SIZE
        chunk = text[start:end]
        chunks.append(chunk)
        start+=CHUNK_SIZE-CHUNK_OVERLAP
    return chunks

#5.定义函数 读取doc文件夹文档 向量化 批量写入qdrant向量库中
def import_docs():
    points=[]
    idx=0
    if not os.path.exists(DOC_FOLDER):
        os.mkdir(DOC_FOLDER)
        print(f"请把txt/md文档放入文件夹：{DOC_FOLDER}")
        return
    for filename in os.listdir(DOC_FOLDER):
        if not filename.endswith((".md",".txt")):
            continue
        file_path = os.path.join(DOC_FOLDER, filename)
        with open(file_path, "r",encoding="utf-8") as f:
            content = f.read()
        chunks = split_text(content)
        for chunk in chunks:
            vec = embed_model.encode(chunk)
            point = PointStruct(id=idx,
                                vector=vec.tolist(),
                                payload={"source": filename, "text": chunk})
            points.append(point)
            idx+=1
    #判断points列表是否不为空
    if points:
        client.upsert(collection_name=COLLECTION_NAME,points=points)
        print(f"成功入库：{len(points)} 条文本块")
    else:
        print("警告：docs文件夹中没有txt/md文当 没有任何向量写入")


#6.定义rag检索核心函数
def search_knowledge(query:str,source_filter:str=None,top_k=3):
    query_vec = embed_model.encode(query)

    search_filter=None
    if source_filter:
        search_filter = Filter(
            must=[FieldCondition(key="source", match=MatchValue(value=source_filter)) ])
    result = client.query_points(collection_name=COLLECTION_NAME, query=query_vec, limit=top_k,
                                 query_filter=search_filter, with_payload=True)

    points = result.points

    print(f"=======用户问题：{query}===============")

    for res in points:
        print(f"相似度分数：{res.score:.4f}")
        print(f"文档来源：{res.payload['source']}")
        print(f"文本片段：{res.payload['text']}\n")
    return points

if __name__ == '__main__':
    #1.调用函数 创建/重建向量集合
    create_collection()
    import_docs()
    search_knowledge("向量数据库的适用场景")
