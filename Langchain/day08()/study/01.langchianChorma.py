from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware,AgentState
from langchain_core.tools import tool
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
from dotenv import load_dotenv
import os
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma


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

# 3.实例化嵌入模型对象
embeddings = OllamaEmbeddings(
    model = "bge-m3",
    base_url = "http://localhost:11434"
)

# 4.创建向量数据库，用来存放长期记忆
vector_db = Chroma(
    collection_name = "long_term_memory",
    embedding_function = embeddings,
    persist_directory = "./long_moery_db"
)
# 5.构建检索器
retriever = vector_db.as_retriever(
    search_kwargs = dict(k=2)
)

# 6. 构建向量长期记忆对象
long_memory = VectorStoreRetrieverMemory(
    retriever = retriever
)

# 7. 初始化对话链
conversation_chain = ConversationChain(
    llm = llm_ai,
    memory = long_memory,
    verbose = True
)

print("===========第一轮对话：写入长期记忆==========")
response1 = conversation_chain.invoke("我叫橘子学生，我正在学习langchian")
print("第一轮AI回答：",response1)

print("==========第二轮对话：写入更多记忆===========")
response2 = conversation_chain.invoke("我正在重点学习Rag与中间件，6大钩子函数")
print("第二轮AI回答：",response2)

print("===========第三轮对话：提问直接读取之前的长期记忆===")
response3 = conversation_chain.invoke("我是谁，我在干嘛")
print(response3)