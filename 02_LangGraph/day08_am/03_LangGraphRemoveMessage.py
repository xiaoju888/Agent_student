"""
trim messages 和 RemoveMessage 对比
    修剪消息：
        使用时机：发给LLM之前预处理消息列表
        效果：临时过滤输入，不修改底层状态存储
        方式：批量裁断头部/尾部多条消息
        记忆：原始消息还保存在检查点，可以恢复
    删除消息：
        使用时机：graph节点内部返回的指令，参与状态更新
        效果：永久修改state里面的消息列表
        方式：根据消息ID精准删除单条消息
        记忆：消息从存放移除，无法回溯找出
什么时候用RemoveMessage？
    1.用户主动要求忘记下一句话、清除某一条对话
    2对话里出现敏感内容，需要立刻从记忆里彻底删除
    3.实现选择性清理，只删除无用的某一条历史消息，保留其余多花

"""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END, MessagesState
from typing import  Annotated
from typing_extensions import TypedDict
from langchain.chat_models import init_chat_model
import operator
from langchain_core.messages import HumanMessage, RemoveMessage
import os
from langchain_core.messages.utils import trim_messages,count_tokens_approximately
from dotenv import load_dotenv
load_dotenv()

#1.配置大模型实例
llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))

#2.定义对话节点：
def chat_node(state:MessagesState):
    print("正在执行：chat_node")
    msg_list = state["messages"]
    print(f"当前会话消息总数：{len(msg_list)}")
    resp = llm.invoke(msg_list)
    print(f"AI回答：{resp.content}")
    return {"messages":[resp]}

#定义消息清理节点：
def clean_old_messages_node(state:MessagesState):
    print("clean_old_messages_node 执行消息清理！！！")
    msg_list = state["messages"]
    print(f"清理前消息数量：{len(msg_list)}")

    #如果消息总是大于3条 才执行清理逻辑
    if len(msg_list) >3:
        #批量构建删除执行，取出前两条消息，根据消息id生成removermessage对象
        remove_ops = [RemoveMessage(id=m.id) for m in msg_list[:2]]
        return {"messages":remove_ops}
    else:
        print("消息数量不足，无需删除！！！")
        return {}

def build_graph():
    checkpointer = InMemorySaver()

    builder = StateGraph(MessagesState)

    builder.add_node("chat_node",chat_node)
    builder.add_node("clean_old_messages_node",clean_old_messages_node)

    builder.add_edge(START,"chat_node")
    builder.add_edge("chat_node","clean_old_messages_node")
    builder.add_edge("clean_old_messages_node",END)

    graph = builder.compile(checkpointer=checkpointer)

    return graph

def main():
    graph = build_graph()

    session_config={"configurable":{"thread_id":"user_001"}}

    print("====第一轮对话：自我介绍========")
    graph.stream(
        {"messages":[HumanMessage(content="你好，我叫张三，目前在郑州工作")]}
        ,config=session_config,
        stream_mode="values"
    )
    print("====第二轮对话：询问我的信息========")
    graph.stream(
        {"messages":[HumanMessage(content="还记得我是谁，在哪里工作吗？")]}
        ,config=session_config,
        stream_mode="values"
    )
    print("====第三轮对话：闲聊========")
    graph.stream(
        {"messages":[HumanMessage(content="最近压力有点大")]}
        ,config=session_config,
        stream_mode="values"
    )
    print("====第四轮对话：再次询问姓名========")
    events = graph.stream({"messages": [HumanMessage(content="我叫什么名字，在哪个城市工作？")]}, config=session_config,
                          stream_mode="values")

    for event in events:
        print(f"实时状态消息数量：{len(event['messages'])}")

if __name__ == '__main__':
    main()