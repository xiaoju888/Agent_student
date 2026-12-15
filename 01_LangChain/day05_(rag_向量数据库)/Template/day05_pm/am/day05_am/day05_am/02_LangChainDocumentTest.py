"""
句子向量化：
    嵌入模型，就是把人类的文字、句子、文本块，转换成一串固定长度的浮点数，这串数字叫做向量，文字意思相近 向量在高维空间距离就近
    如果文字意思不相同，向量距离就远，计算机看不懂文字，但是他可以计算向量之间的距离 实现语义搜索

核心方法：
    1.embed_query：对单个查询句子做向量化
    2.embed_documents：批量对多个文档块向量化

文档向量化的注意事项：
    1.必须先分块再向量化，大块文本要切割，不要整篇文档直接向量化
    2.每一个文本块对应唯一的一条向量，入库时原文和向量必须成对保存，检索拿到向量之后，最终需要返回原文给大模型
    3.同一个项目：文档向量化、用户提问向量化、必须使用同一个嵌入模型，，模型不一样，向量空间不一样，检索会失效
"""
import os

#更改镜像下载站点
os.environ['HF_ENDPOINT'] = "https://hf-mirror.com"
from langchain_huggingface import HuggingFaceEmbeddings

#实例化嵌入模型对象
embed_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-mpnet-base-v2")


doc_chunks=[
    "RAG检索增强生成，利用私有文档作为参考资料，减少大模型的幻觉",
    "向量数据库专门存储文本的嵌入向量，支持快速语义相似度检索"
]

user_query="RAG如和降低大模型的幻觉问题？"

doc_vectors = embed_model.embed_documents(doc_chunks)

print(f"文档快向量数量：{len(doc_vectors)}")
print(f"每个向量维度长度：{len(doc_vectors[0])}")
print(f"第一个文档前10个数字：{doc_vectors[0][:10]}")


#调用query方法
query_vector = embed_model.embed_query(user_query)

print("用户问句向量维度：",len(query_vector))
print("用户查询向量前10个数组：",query_vector[:10])