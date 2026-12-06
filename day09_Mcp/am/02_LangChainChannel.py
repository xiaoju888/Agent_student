from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_classic.agents import create_react_agent,AgentExecutor
from langchain_core.tools import tool
from langchain_core.runnables import RunnableLambda,RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

load_dotenv(verbose=True)

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

vector_db = Chroma(collection_name="middleware_long_memory", embedding_function=embeddings,
                persist_directory="./middleware_memory_db")

retriever = vector_db.as_retriever(search_kwargs={"k": 2})

vector_db.add_texts(["用户是李老师，AI讲师，负责langchain全套记忆授课体系"])

#======================中间件逻辑
def pre_middleware(input_dict:dict)->dict:
    """前置中间件 search检索长期记忆，附加到输入"""
    user_query = input_dict["input"]
    dosc = retriever.invoke(user_query)
    memory_content = "\n".join([doc.page_content for doc in dosc])
    input_dict["long_memory"]=memory_content
    return input_dict

def post_middleware(input_dict:dict):
    """后置中间件：对话结束，抽取事实存入长期记忆"""
    user_msg = input_dict["input"]
    ai_msg = input_dict["output"]
    #写抽取提示词，交给大模型，从一轮对话里面提取需要长期保存的事实
    extract_prompt=f"""
    从下面对话提取一条需要长期保存的事实，只输出事实文本
    用户：{user_msg}
    AI：{ai_msg}
"""
    fact = llm.invoke(extract_prompt).content
    vector_db.add_texts([fact])
    return input_dict
#构建prompt和执行链
#构建提示词模版 预留两个占位符
#{long_memory} 防止中间件查到的长期记忆
#input 方用户的问题
prompt = ChatPromptTemplate.from_template("""
[长期记忆信息]
{long_memory}
回答用户问题：{input}""")


#组装完成链路 前置中间件+LLM链+后置中间件
chain=(
    RunnableLambda(pre_middleware)
    | RunnablePassthrough.assign(
        output=prompt | llm | StrOutputParser()
    )
    | RunnableLambda(post_middleware)
)

print("==============第一轮请求测试：执行请求，中间件自动访问长期记忆==========")
resp = chain.invoke({"input": "你知道我是做什么工作的吗？"})
print("大模型回答：",resp["output"])

print("==============第二轮对话：新增对话，后置中间件自动保存记忆==========")
resp2 = chain.invoke({"input": "我上课会讲解中间件访问长期记忆这个知识点"})
print("大模型回答：",resp2["output"])

print("=========== 验证后置中间件写入的记忆============")
res_docs = retriever.invoke("李老师上课讲什么？")

for doc in res_docs:
    print(doc.page_content)