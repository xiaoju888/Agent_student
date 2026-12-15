#1.导入配置：
import pprint

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
import os

load_dotenv()

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#实例化嵌入模型对象
embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

#创建三个独立的向量库 分别存放三种长期记忆
db_declare = Chroma(collection_name="declarative_memory", embedding_function=embeddings, persist_directory="./mem_declare")

db_episodic = Chroma(collection_name="episodic_memory", embedding_function=embeddings, persist_directory="./mem_episodic")

db_procedural = Chroma(collection_name="procedural_memory", embedding_function=embeddings,
                persist_directory="./mem_procedural")


#3给每个向量库分别创建检索器
retriever_declare = db_declare.as_retriever(search_kwargs={"k": 1})
retriever_episodic = db_episodic.as_retriever(search_kwargs={"k": 1})
retriever_procedural = db_procedural.as_retriever(search_kwargs={"k": 1})

mem_declare = VectorStoreRetrieverMemory(retriever=retriever_declare)
mem_episodic = VectorStoreRetrieverMemory(retriever=retriever_episodic)
men_procedural = VectorStoreRetrieverMemory(retriever=retriever_procedural)

print("=============== 1.写入陈述性记忆  客观事实======")
mem_declare.save_context({"input":"用户信息"},{"output":"用户是王老师，AI讲师，主讲langchain和RAG"})
print("陈述性记忆写入完成，保存用户客观事实！！！")

print("===============2. 写入情景记忆 某次事件场景============")
mem_episodic.save_context({"input":"2026-11课堂对话"},{"output":"今天课堂上我们讨论了记忆治理策略的摘要方案"})
print("情景记忆写入完成：保存发生过的事件")

print("===============3. 写入程序性记忆 做事规则=============")
men_procedural.save_context({"input":"回答规则"},{"output":"讲解技术点，要小白易懂，讲课内容适合直接朗读"})
print("程序记忆写入完成，用户回答的规则习惯")

print("================a.测试陈述性记忆=============")
res_data = mem_declare.load_memory_variables({"input": "用户是谁？"})
print(res_data["history"])

print("================b.测试读取情景记忆=============")
res_data2 = mem_episodic.load_memory_variables({"input": "之前课堂上讲了什么？"})
print(res_data2["history"])

print("================c.测试读取程序性记忆------------------")
res_data3 = men_procedural.load_memory_variables({"input": "你回答问题的要求是什么？"})
print(res_data3["history"])