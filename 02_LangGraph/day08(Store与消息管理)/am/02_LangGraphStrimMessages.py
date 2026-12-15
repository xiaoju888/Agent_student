from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END, MessagesState
from typing import  Annotated

from openai import base_url
from typing_extensions import TypedDict
from langchain.chat_models import init_chat_model
import operator
from langchain_core.messages import HumanMessage
import os
from langchain_core.messages.utils import trim_messages,count_tokens_approximately
from dotenv import load_dotenv
load_dotenv()


#1.模型配置：
llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))


#2,定义对话节点
def chat_node(state:MessagesState):
    print("====进入对话节点：==================")
    raw_messages = state["messages"]
    #粗略统计原始消息总token
    raw_token = count_tokens_approximately(raw_messages)
    print(f"裁剪前 | 消息条数：{len(raw_messages)} | 预估token：{raw_token}")

    #消息裁剪函数
    chat_messages = trim_messages(raw_messages, strategy="first", token_counter=count_tokens_approximately, max_tokens=300,
                             start_on="human", include_system=False)
    trim_token = count_tokens_approximately(chat_messages)
    #统计裁剪完成后的消息token
    print(f"裁剪后 | 消息条数：{len(chat_messages)} | 预估token：{trim_token}")

    resp = llm.invoke(chat_messages)
    print(f"AI输出：{resp.content}")
    return {"messages":[resp]}

def build_graph():
    checkpoint = InMemorySaver()
    builder = StateGraph(MessagesState)
    builder.add_node(chat_node)

    builder.add_edge(START,"chat_node")
    builder.add_edge("chat_node",END)

    graph = builder.compile(checkpointer=checkpoint)
    return graph
def main():
    graph = build_graph()

    session_cfg={"configurable":{"thread_id":"session_001"}}

    print("====正常对话 消息少 不会触发裁剪===========")
    graph.invoke(
        {"messages":[HumanMessage(content="你好，我叫梁远宵，我住在郑州")]},
        config=session_cfg
    )
    graph.invoke(
        {"messages":[HumanMessage(content="我平时喜欢骑行")]},
        config=session_cfg
    )
    print("=======阶段2：持续发送大量的长文本消息，触发消息裁剪================")
    batch_msg=[]
    for i in range(15):
        batch_msg.append(HumanMessage(
            content=f"闲聊消息{i+1}：今天天气不做，适合出门骑行，路上风景很好，微风，温度适宜，很适合户外活动"
        ))
    batch_msg.append(HumanMessage(content="还记得我叫什么、住在哪个城市吗？"))

    result = graph.invoke({"messages": batch_msg}, config=session_cfg)


if __name__ == '__main__':
    main()