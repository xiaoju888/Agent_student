"""
项目需求：
    1.接收用户工单，工单包含用户提问、退款金额等信息，全程写在状态里流转
    2.路由分支：根据工单类型自动走不同业务分支，用条件边做动态路由
    3.开启checkpoint检查点，退款大额工单时，人为暂停图执行，人工确认后恢复继续跑
    4.高级特性：副作用日志写入，防止重复执行，子任务拆分、快照持久化
    5.使用functional API的@task处理副作用，解决前面说的副作用重复执行陷阱
    6.业务流程：接收工单->工单分类->分支处理(咨询/投诉/退款)->输出结果，大额退款可人工介入


"""

import os
import re
from pathlib import Path
from typing import TypedDict, Literal

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import OllamaEmbeddings
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import task
from langgraph.graph import StateGraph,START,END
from langgraph.types import interrupt, Command

load_dotenv()
#2.获取脚本所在路径
BASE_DIR = Path(__file__).resolve().parent


#1.构建向量知识库：
#1.读取售后知识库文本，
with open(BASE_DIR / "shop_knowledge.txt","r",encoding="utf-8") as f:
    knowledge_text = f.read()
#2.切分文档
doc_list=[]
for paragraph in knowledge_text.splitlines():
    #判断：行内容不为空，并且不是#开头的注释行，才纳入知识库
    if paragraph.strip() and not paragraph.startswith("#"):
        #将纯文本凤凰为langchain标准的document对象
        doc_list.append(Document(page_content=paragraph.strip()))

#3.初始化嵌入模型 +chroma向量数据库
embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

#向量持久化到本地文件
persist_dir = str(BASE_DIR / "chroma_shop_db")

#判断磁盘上向量库文件是否已经存在
if os.path.exists(persist_dir):
    #如果已经创建过了就直接加载，否则每运行一次就会把同样的文档再塞进去一遍，越积越多
    print("检测到已经有向量库，直接加载，跳过重复构建！！！1")
    vector_db = Chroma(persist_directory=persist_dir, embedding_function=embeddings)
else:
    #如果说不存在，代表第一次运行，从文档列表全新构建向量库，持久化保存到磁盘
    vector_db = Chroma.from_documents(documents=doc_list, embedding=embeddings, persist_directory=persist_dir)

#创建检索器 把向量库转换为langchain标准检索器组件
retriever = vector_db.as_retriever(search_kwargs={"k": 2})

#获取大模型密钥
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

llm = init_chat_model(model="deepseek-flash", api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL, temperature=0)


#定义工作流状态state
class WorkOrderState(TypedDict):
    user_query: str
    order_type:Literal["consult","complaint","refund",None]
    refund_amount:float
    reply_content:str
    human_approve:bool
    rag_context:str

#实例化内存检查点对象
checkpointer = InMemorySaver()

#使用functional API @task副作用任务 防止重复写日志
@task
def save_work_order_log(order_info:str):
    print("=========@task执行：写入工单日志============")
    with open(BASE_DIR / "work_order_log.txt","a",encoding="utf-8") as f:
        f.write(order_info+"\n")
    return "日志保存成功！！！"

#定义图节点：
def classify_work_order(state:WorkOrderState):
    #1.节点1：工单分类节点
    print("=====进入节点：工单分类===========")
    classify_prompt = ChatPromptTemplate.from_template("""
    你是工单分类器。阅读用户工单，只返回下面其中一个单词：consult（咨询）、complaint（投诉）、refund（退款）
    用户工单内容：{query}
    规则：提到退款返回refund；表达不满投诉返回complaint；其余售后问题返回consult。
    只输出单词，不要多用于文字""")
    #使用langchain管道 prompt输出直接传入LLM 组装成可以调用的链chain
    chain = classify_prompt | llm
    #invoke调用大模型链 传入字典填充模板里面query的占位符 传入用户工单
    res = chain.invoke({"query": state["user_query"]})
    #获取大模型返回的内容 strip取出前后空格换行
    order_type = res.content.strip()
    print(f"工单分类结果：{order_type}")

    #准备要更新到状态里面的字段，组装成自带呢
    new_state = {"order_type": order_type}
    #如果分类结果是退款工单，提取退款金额逻辑
    if order_type == "refund":
        nums = re.findall(r"\d+", state["user_query"])
        if nums:
            new_state["refund_amount"] = float(nums[0])
    return new_state
#2.处理咨询工单
def handle_consult(state:WorkOrderState):
    print("==================进入节点：咨询工单+RAG知识库检索============")
    search_docs = retriever.invoke(state["user_query"])
    #使用列表推导式，取出每一个document对象的page_content文本 用换行拼接成一个长字符串
    rag_context = "\n".join([doc.page_content for doc in search_docs])

    print(f"RAG检索到知识库内容：\n{rag_context}")
    # 定义RAG提示词 用于检索到的知识库回答用户问题，不要编
    rag_prompt = ChatPromptTemplate.from_template("""
    你是电商客服，请严格根据下面【知识库内容】回答用户问题，知识库没有提到的内容如实告诉用户无法解答。
    【知识库内容】
    {context}
    用户问题：{user_question}
    回答简洁友好。
    """)

    chain = rag_prompt | llm

    answer = chain.invoke({"context": rag_context, "user_question": state["user_query"]})

    reply = answer.content

    print(f"RAG生成客户回复：{reply}")

    #调用task装饰器的副作用函数 写入日志
    save_work_order_log(f"【咨询工单】问题：{state['user_query']}，知识库检索结果：{rag_context}，回复：{reply}")
    #更新状态
    return {"reply_content":reply,"rag_context":rag_context}

#定义投诉处理工单
def handle_complaint(state:WorkOrderState):
    print("=======进入节点：处理投诉工单==================")
    reply="非常抱歉给您带来不好的体验！我们已经登记您的投诉，客服专员会在24小时内联系您处理。"
    print(f"投诉回复：{reply}")
    save_work_order_log(f"【投诉工单】问题：{state['user_query']}，回复：{reply}")
    return {"reply_content":reply}

#定义退款业务处理
def handle_refund(state:WorkOrderState):
    print("====进入节点：退款业务处理==============")
    amount = state["refund_amount"]
    threshold=100
    if amount>=threshold:
        approve = interrupt(
            {"类型": "退款人工审核", "退款金额": amount, "说明": "金额超国标阈值，需要人工审核后才能退款"})
        if approve:
            reply=f"您申请的退款：{amount} 元，人工审核已通过，款项1-3个工作日原路返回。"
        else:
            reply=f"您申请的退款：{amount} 元，人工审核未通过，请联系客服了解具体原因。"
        print(reply)
        save_work_order_log(f"【退款工单】 金额：{amount}，人工审核结果：{bool(approve)}，回复：{reply}")
        return {"reply_content":reply,"human_approve":bool(approve)}
    else:
        reply=f"您申请退款：{amount} 元，自动完成审核通过，款项1-3个工作日原路返回！！！"
        print(reply)
        save_work_order_log(f"【退款工单】金额：{amount}，回复：{reply}")
        return {"reply_content":reply}

#定义条件路由函数
def route_work_order(state:WorkOrderState):
    order_type = state["order_type"]
    if order_type == "consult":
        return "consult_node"
    elif order_type == "complaint":
        return "complaint_node"
    elif order_type == "refund":
        return "refund_node"

#构建编译图：
builder = StateGraph(WorkOrderState)

builder.add_node("classify_node",classify_work_order)
builder.add_node("consult_node",handle_consult)
builder.add_node("complaint_node",handle_complaint)
builder.add_node("refund_node",handle_refund)

#添加普通边
builder.add_edge(START,"classify_node")
#添加条件边
builder.add_conditional_edges(
    source="classify_node",
    path=route_work_order,
    path_map={
        "consult_node":"consult_node",
        "complaint_node":"complaint_node",
        "refund_node":"refund_node"
    }
)

#添加普通边 业务节点 执行完成，流向END终点，整个图结束
builder.add_edge("consult_node",END)
builder.add_edge("complaint_node",END)
builder.add_edge("refund_node",END)

graph = builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    print("=========智能工单Agent 启动===========")
    thread_config={"configurable":{"thread_id":"work-order-001"}}

    print("=============1.咨询工单==============")
    input1={
        "user_query":"订单没有发货，我想修改地址",
        "order_type":None,
        "refund_amount":0.0,
        "reply_content":"",
        "human_approve":False,
        "rag_context":""
    }
    res1 = graph.invoke(input1, config=thread_config)
    print("最终客服回复：",res1["reply_content"])

    print("=============2.投诉工单==============")
    thread_config2={"configurable":{"thread_id":"work-order-002"}}
    input2={
        "user_query":"收到商品破损，包装烂掉了，非常不满意",
        "order_type":None,
        "refund_amount":0.0,
        "reply_content":"",
        "human_approve":False,
        "rag_context":""
    }
    res2 = graph.invoke(input2, config=thread_config2)
    print("最终客服回复：",res2["reply_content"])

    print("===============3.大额退款工单=============")
    thread_config3={"configurable":{"thread_id":"work-order-003"}}
    input3={
        "user_query":"申请全额退款退款320元，收到货物破损，申请",
        "order_type":None,
        "refund_amount":0.0,
        "reply_content":"",
        "human_approve":False,
        "rag_context":""
    }
    res3 = graph.invoke(input3, config=thread_config3)
    print("图一暂停，等待人工审核，中断信息：",res3["__interrupt__"][0].value)
    snapshot = graph.get_state(thread_config3)
    print("待执行节点：不为空说明图停住了",snapshot.next)

    print("===========模拟人工后台审核通过，恢复工作流=============")
    res_alter_audit = graph.invoke(Command(resume=True), config=thread_config3)

    print("审核完整最终回复：",res_alter_audit["reply_content"])