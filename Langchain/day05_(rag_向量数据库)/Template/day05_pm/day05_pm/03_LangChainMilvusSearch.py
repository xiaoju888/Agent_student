import os
from pymilvus import MilvusClient
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough,RunnableLambda
from dotenv import load_dotenv
load_dotenv()

#1.创建milvus客户端
client = MilvusClient(uri="./milvus_demo2.db")

#2.加载集合到内存
client.load_collection(collection_name="demo2_collection")

#3.加载本地bge中文嵌入模型
embed_model = HuggingFaceEmbeddings(
    model_name=os.path.expanduser("../model/bge-base-zh-v1.5"))

#4.定义检索函数 完成向量库召回逻辑
def retrieval(query,embed_model,client):
    query_embedding = embed_model.embed_query(query)
    #调用milus接口执行向量相似度 检索
    context = client.search(
        collection_name="demo2_collection",
        data=[query_embedding],
        anns_field="vector",
        search_params={"metric_type": "L2"},
        output_fields=["text", "metadata"],
        limit=3)
    return context


#5.初始化大模型客户端
llm = init_chat_model(
    model="deepseek-flash",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL")
)

#6.构建提示词模版
template = ChatPromptTemplate.from_messages(
    [("system", "# 任务\n\n 根据上下文参考，回答用户问题。\n\n上下文参考：\n\n{context}"),
     ("human", "{query}")])

#7.LCEL语法 组装RAG完整的链路
rag_chain=(
    {
        "query":RunnablePassthrough(),
        "context":lambda x: retrieval(query=x,embed_model=embed_model,client=client)
    }
    | RunnableLambda(lambda x: print(x) or x)
    | template
    | llm
    | StrOutputParser()
)

res_chunks = rag_chain.stream(input="不动产被占有了怎么办？")

#循环遍历流式迭代器 逐块打印
for chunk in res_chunks:
    print(chunk,end="",flush=True)