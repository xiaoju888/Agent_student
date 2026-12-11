from langchain_huggingface import HuggingFaceEmbeddings

embed_model = HuggingFaceEmbeddings(
    model_name=r"D:\Code\Vscode\Agent_project\day05_(rag_向量数据库)\study\model\bge-base-zh-v1.5"
)

# 单条问题向量化
query_vector = embed_model.embed_query("什么是RAG？")

# 批量文档向量化
documents = ["RAG是一种检索增强生成技术", "Milvus是一种向量数据库"]

doc_vectors = embed_model.embed_documents(documents)

print(len(query_vector))
print(len(doc_vectors))
print(len(doc_vectors[0]))