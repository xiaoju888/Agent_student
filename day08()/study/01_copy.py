from langchain.chat_models import init_chat_model
from langchain.agents import create_agent, AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain_core.tools import tool
from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaEmbeddings
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
from dotenv import load_dotenv
import os

# 1.加载env环境
load_dotenv()

# 2.初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2
)

#3.实例化嵌入模型对象
embeddings = OllamaEmbeddings(
    model = "bge-m3",
    base_url = "http://localhost:11434"
)

#4.创建向量数据库
vector_db = Chroma(
    collection_name = "long_term_memory",
    embedding_function = embeddings,
    persist_directory = "./Chroma_db"
)

# 5. 创建检索器
retriever = vector_db.as_retriever(
    search_kwargs = dict(k=2)
)

# 6.构建向量长期存储对象
long_memory = VectorStoreRetrieverMemory(
    retriever = retriever
)

#7.构建对话链
conversation_chain = ConversationChain(
    llm = llm_ai,
    memory = long_memory,
    verbose = True
)

#测试
print("=========第一轮对话：写入长期对话=======")
response1 = conversation_chain.invoke("我是小橘学生，我正在学习langchain")
print(response1["response"])

print("=========第二轮对话：继续添加进长期对话======")
response2 = conversation_chain.invoke("我正在学习langchian的Rag相关知识，以及langchian的发展史")
print(response2["response"])

print("========第三轮对话：检测长期对话，提前之前的记忆")
response3 = conversation_chain.invoke("我叫什么，我要干什么")
print(response3["response"])