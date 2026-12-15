from langgraph.checkpoint.sqlite import SqliteSaver
from typing_extensions import TypedDict,NotRequired
from langgraph.graph import StateGraph,START,END
from langgraph.checkpoint.memory import InMemorySaver
from typing import Annotated
import operator
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv
import os

"""
langgraph+sqlite checkpoint 持久化记忆
"""
load_dotenv(verbose=True)
#配置大模型：
llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))

#定义状态结构：
class ChatState(TypedDict):
    messages:Annotated[list,operator.add]


#定义聊天节点：“
def chatbot(state:ChatState):
    print("执行：chatbot  节点")
    resp = llm.invoke(state["messages"])
    return {"messages":[resp]}

#构建langgraph图：
def build_agent_graph(db_path:str ="./agent_checkpoint.db"):
    import sqlite3
    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpoint = SqliteSaver(conn)

    #定义图状态构造器：
    builder = StateGraph(ChatState)

    builder.add_node("chat",chatbot)

    builder.add_edge(START,"chat")
    builder.add_edge("chat",END)

    graph = builder.compile(checkpointer=checkpoint)

    return graph,conn
def main():
    print("===langgraph sqllite持久化记忆+大模型 演示")
    graph,db_conn = build_agent_graph("./agent_checkpoint.db")
    session_1_cfg={"configurable":{"thread_id":"session_001"}}
    session_2_cfg={"configurable":{"thread_id":"session_002"}}

    #会话1：
    # print("=====会话1：同一个thread 持续记忆===========")
    # res1 = graph.invoke({"messages": [HumanMessage(content="你好，我叫张三")]}, config=session_1_cfg)
    # print("用户：你好，我叫张三")
    # print(f"AI：{res1["messages"][-1].content}")

    #开启第二轮对话
    res2 = graph.invoke({"messages": [HumanMessage(content="我叫什么名字？")]}, config=session_1_cfg)
    print("用户：我叫什么名字")
    print(f"AI：{res2["messages"][-1].content}")

    #读取数据中持久保存的完整的状态快照
    state_seesion = graph.get_state(session_1_cfg)

    for msg in state_seesion.values["messages"]:
        print(f" {msg.type}:{msg.content}")

    print("==========更换thread_id  全新对话 无历史记忆============")
    res3 = graph.invoke({"messages": [HumanMessage(content="我叫什么名字？")]}, config=session_2_cfg)
    print("用户：我叫什么名字")
    print(f"AI：{res3["messages"][-1].content}")
    db_conn.close()


if __name__ == '__main__':
    main()