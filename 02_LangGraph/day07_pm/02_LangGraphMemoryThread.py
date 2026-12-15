from typing_extensions import TypedDict,NotRequired
from langgraph.graph import StateGraph,START,END
from langgraph.checkpoint.memory import InMemorySaver
from typing import Annotated
import operator
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv
import os

load_dotenv(verbose=True)
#1.定义状态：
class ChatState(TypedDict):
    messages:Annotated[list,operator.add]

#2.初始化大模型
llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))

#3.定义agent聊天节点
def chatbot(state:ChatState):
    print("执行：chatbot  节点")
    resp = llm.invoke(state["messages"])
    return {"messages":[resp]}

#4.构建并编译图：
def build_graph():
    checkpointer = InMemorySaver()

    graph_builder = StateGraph(ChatState)

    graph_builder.add_node("chatbot",chatbot)

    #定义流程边
    graph_builder.add_edge(START,"chatbot")
    graph_builder.add_edge("chatbot",END)

    graph = graph_builder.compile(checkpointer=checkpointer)
    return graph

def main():
    graph = build_graph()
    #定义会话配置字典
    session_1_cfg={"configurable":{"thread_id":"session_001"}}
    session_2_cfg={"configurable":{"thread_id":"session_002"}}

    print("=====会话1：同一个thread 持续记忆===========")
    res1 = graph.invoke({"messages": [HumanMessage(content="你好，我叫张三")]}, config=session_1_cfg)
    print("用户：你好，我叫张三")
    print(f"AI：{res1["messages"][-1].content}")

    #开启第二轮对话
    res2 = graph.invoke({"messages": [HumanMessage(content="我叫什么名字？")]}, config=session_1_cfg)
    print("用户：我叫什么名字")
    print(f"AI：{res2["messages"][-1].content}")

    state = graph.get_state(session_1_cfg)
    print("session_001完整历史信息！！！")
    for msg in state.values["messages"]:
        print(f"{msg.type}  :  {msg.content}")

    print("==========更换thread_id  全新对话 无历史记忆============")
    res3 = graph.invoke({"messages": [HumanMessage(content="我叫什么名字？")]}, config=session_2_cfg)
    print("用户：我叫什么名字")
    print(f"AI：{res3["messages"][-1].content}")
if __name__ == '__main__':
    main()