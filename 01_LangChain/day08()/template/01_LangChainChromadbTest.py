#1.导入配置：
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
import os
load_dotenv(override=True)

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))


#实例化嵌入模型对象
embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")


#创建向量数据库 用来存放长期记忆
vector_db = Chroma(collection_name="long_term_memory", embedding_function=embeddings, persist_directory="./long_memory_db")


#构建检索器
retriever = vector_db.as_retriever(search_kwargs=dict(k=2))

#构建向量长期记忆对象
long_memory = VectorStoreRetrieverMemory(retriever=retriever)

conversation_chain = ConversationChain(llm=llm, memory=long_memory, verbose=True)

print("==========第一轮对话：写入长期记忆：=============")
res1 = conversation_chain.invoke("我叫张老师，我正在学习langchain，准备给学生上AI大模型课程")
print("AI回答：", res1["response"])

print("=========第二轮对话：写入更多长期记忆================")
res2 = conversation_chain.invoke("我上课重点讲解记忆治理策略、RAG检索增强生成")
print("AI回答：",res2["response"])


print("===========新建会话 直接提问 读取长期记忆====================")
res3 = conversation_chain.invoke("你还记得我是谁，我在做什么吗？")
print("AI回答：",res3["response"])