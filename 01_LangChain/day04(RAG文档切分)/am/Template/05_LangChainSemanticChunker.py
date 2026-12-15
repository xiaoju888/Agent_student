#语义分块器：
#不再靠字数、换行符切文本。它就会读取句子含义，把意思相近，同一个主题的内容放到一起，当发现前后句子主题发生变化的时候。才在这里切一刀，保证每一块语义的完整连贯
from email.mime import text

#核心原理：
#把句子转换成嵌入向量，用向量来判断语义相似度

#语义分隔VS传统递归字符分隔：
# 1.分隔依据
#语义分隔：依靠嵌入向量相似度，看看一
#传统字符分割：依靠固定字符、换行、标点符号，只看文字符号
#2.语义完整性
#语义分隔：保持主题连贯 同一个主题不会被切断
#传统字符分割：有可能在句子中间、知识点中间切断，破坏逻辑
#3.计算成本：
#语义分割：成本很高，因为需要调用嵌入模型做向量计算 耗费资料 速度慢
#传统字符分割：成本低，只是字符串处理，运算很快
#4.适用场景：
#语义分隔：对检索精度要求吧高，需要高语义一致性的任务
#传统分隔：普通简单文档预处理，追求速度、节省成本



from langchain_experimental.text_splitter import SemanticChunker
from langchain_ollama import OllamaEmbeddings

#1.实例化向量模型对象
ollama_model = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

#定义我们要切分的原始文本
text="""RAG（检索增强生成，Retrieval-Augmented Generation）‌ 是当前大模型落地最主流的工程化技术范式，核心是让大模型“开卷考试”，先查资料再作答，从机制上缓解纯大模型的固有缺陷。

核心解决的3个痛点
突破大模型训练数据的时间截止点限制，可接入训练后产生的最新信息
打通企业私有知识库，让大模型掌握内部文档、产品手册等未公开数据
从源头抑制大模型幻觉，生成的答案可追溯到具体参考资料片段
基础工作流程
RAG分为两条完全独立的流水线：

‌离线索引阶段‌：文档加载 → 文本切块 → 向量化 → 写入向量数据库，一次构建可反复使用
‌在线问答阶段‌：用户提问 → 语义检索召回Top-K相关片段 → 拼接上下文送入大模型 → 生成最终答案"""

#实例化语义切分器
semantic_chunker = SemanticChunker(
    # 1.传入向量模型 切分器 靠这个模型把句子变成向量
    ollama_model,
    # 2.断点判断方式 百分位法  这是最常用的一种
    breakpoint_threshold_type="percentile",
    # 相邻两个句子的相似度差距：超过65%分为的差距
    breakpoint_threshold_amount=65.0,
    # 正则表达式 ：先把原文拆成一句一句
    sentence_split_regex=r"(?<=[。？!])\s+"

)

chunks = semantic_chunker.split_text(text)
for index,chunk in enumerate(chunks):
    print(f"语义快：{index+1}  =============")
    print(chunk)