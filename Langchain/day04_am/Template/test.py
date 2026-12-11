from langchain_huggingface import HuggingFaceEmbeddings

# 使用一个轻量级的模型进行测试
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
text = "This is a test document."
query_result = embeddings.embed_query(text)

print(f"嵌入向量维度: {len(query_result)}")
# 如果成功，将打印出一个数字（通常是 384），而不是报错。