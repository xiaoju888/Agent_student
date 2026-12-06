import os
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pymilvus import MilvusClient
from langchain_docling.loader import DoclingLoader,ExportType
# 放在脚本第一行，全局生效
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
# 可选：设置模型本地缓存目录，避免重复下载
os.environ["HF_HUB_CACHE"] = r"D:\develop\pythonCode\LangChainDemo\huggingface_cache"

#1.初始化向量数据库客户端
client = MilvusClient(uri="./milvus_demo.db")


#2.定义我们要解析读取的文件路径：
FILE_PATH="./我最爱的人.txt"

loader = DoclingLoader(file_path=FILE_PATH, export_type=ExportType.MARKDOWN)

#调用load方法 真正读取文件
documents = loader.load()


#3.文档文本切分 把大文档切分成多个文本块
chunks = RecursiveCharacterTextSplitter(separators=["\n\n", "\n", "，", "！", "？", "。", " "], chunk_size=400,
                                                 chunk_overlap=50).split_documents(documents)


#4.加载bge嵌入模型
embed_model = HuggingFaceEmbeddings(
    model_name=os.path.expanduser("../model/bge-base-zh-v1.5"))


#5.批量文本向量化 文字转768维数字向量
text_list = [chunk.page_content for chunk in chunks]
embeddings = embed_model.embed_documents(text_list)


#6.组装milvus数据库需要的插入数据格式
data=[
    {
        "vector":embedding,
        "text":chunk.page_content,
        "metadata":chunk.metadata,
    }for embedding,chunk in zip(embeddings,chunks)
]

#7.批量把数据插入milvus的demo_collection集合中

res = client.insert(collection_name="demo_collection", data=data)
print(res)