from langchain.chat_models import init_chat_model
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaEmbeddings
from dotenv import load_dotenv
import os



# 1.加载env环境
load_dotenv()

# 2.初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    timeout = 30,
    max_retries = 2
)

#3.嵌入型模型实例化
embeddings = OllamaEmbeddings(
    model = "bge-m3",
    base_url = "http://localhost:11434"
)

#4.创建向量数据库
vector_db = Chroma(
    collection_name = "long_term_memory",
    embedding_function = embeddings,
    persist_directory = "./xiaojutype_db"
)

#5.创建向量检索器
retriever1 = vector_db.as_retriever(
    search_kwargs = {"k":2}
)
"""
.........不写了 和前面一差不多
"""
