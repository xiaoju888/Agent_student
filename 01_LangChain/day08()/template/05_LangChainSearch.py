from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
import os
from langchain_core.prompts import ChatPromptTemplate

#初始化嵌入模型
embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")


#创建向量数据库
vertor_db = Chroma(collection_name="memory_search_demo", embedding_function=embeddings,
                persist_directory="./search_memory_db")


#先定义多条长期记忆 put存入
memory_facts=[
    "用户叫王老师，是AI讲师",
    "王老师讲课内容包含RAG、langchain记忆",
    "王老师上课喜欢用代码案例演示知识点",
    "王老师的课程面向零基础学员"
]

vertor_db.add_texts(memory_facts)

#search检索方法
retriever = vertor_db.as_retriever(search_kwargs={"k": 2})

print("===执行search检索 ")
query="我讲课有什么特点？"
search_result = retriever.invoke(query)

print("search检索的记忆结果：")
for index,doc in enumerate(search_result):
    print(f"检索结果：{index+1}，{doc.page_content}")

print("=====第二次search检索")
query2="你知道我是谁吗？"

search_result2 = retriever.invoke(query2)
print("search检索的记忆结果：")
for index,doc in enumerate(search_result2):
    print(f"检索结果：{index+1}，{doc.page_content}")