import pprint

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
import os
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

vector_db = Chroma(collection_name="memory_get_put", embedding_function=embeddings, persist_directory="./get_put_memory")

retriever = vector_db.as_retriever(search_kwargs={"k": 2})

long_memory = VectorStoreRetrieverMemory(retriever=retriever)

print("============1.调用put 写入长期记忆------------")
long_memory.save_context(
    inputs={"input":"我是王老师，讲授langchain课程，需要写教学案例"},
    outputs={"output":"好的，我记住了，后续可以帮你编写langchain讲课案例"}
)

print("put执行完成，记忆已经存入向量数据库")



print("=============2.调用get 读取长期记忆==============")
memory_result = long_memory.load_memory_variables({"input": "你还记得我是做什么的吗？"})

print("get读取到的长期记忆内容：")
print(memory_result["history"])

print("============2.再次put 新增第二条长期记忆=============")
long_memory.save_context(
    inputs={"input":"我的课程重点讲解长期机器的get和put方法"},
    outputs={"output":"收到，我会记住你课程重点包含长期记忆get、put接口"}
)
print("第二条记忆put保存成功===")

print("=============再次调用get提问测试检索===========")
memory_result2 = long_memory.load_memory_variables({"input": "我的课程讲哪些内容？"})
print(memory_result2["history"])