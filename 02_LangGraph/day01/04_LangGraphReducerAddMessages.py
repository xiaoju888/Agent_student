from typing import List,Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.graph.message import  add_messages


#1.定义全局状态模版
class AddMessagesState(TypedDict):
    """
    全局状态定义
    Annotated 第一个参数List 声明message字段底层是列表
    Annotated 第二个参数：绑定这个字段使用的规约函数
    注意：只要写了Annotated绑定add_messages 此字段就放弃默认覆盖reducer 走追加合并逻辑
    """
    messages: Annotated[List,add_messages]

#2.定义第一个节点函数
def chat_node_1(state:AddMessagesState)->dict:
    """并行节点1：返回一条assistant消息"""
    #返回自带呢key=message 值是列表 列表里面放消息元组内容
    #底层隐形动作：
    #1.返回之后，add_messages这个reduce被触发
    #2.元组 自动转换为AIMessages对象
    #3.不会覆盖原来的列表 而是把这条消息追加到列表末尾
    return {"messages":[("assistant","hello from node 1")]}
#定义并行节点2
def chat_node_2(state:AddMessagesState)->dict:
    """并行节点2 和chat_node1 同时并发执行 返回另外一条消息"""
    #同样 返回消息元组 会被自动转换为消息对象，交给add_messages做合并追加
    #注意：这是并行一点 两个节点同时输出messages，如果是默认的，会发生丢失消息
    return {"messages":[("assistant","hello from node 2")]}

def run_demo():
    print("=========2.add_messages reducer 消息列表专用演示：")

    builder = StateGraph(AddMessagesState)

    builder.add_node("chat1",chat_node_1)
    builder.add_node("chat2",chat_node_2)

    builder.add_edge(START,"chat1")
    builder.add_edge("chat1",END)
    builder.add_edge(START, "chat2")
    builder.add_edge("chat2",END)

    graph = builder.compile()

    init_state={"messages":[("user","hi zhangsan")]}

    res = graph.invoke(init_state)

    print(f"初始状态：{{'messages':[('user','hi zhangsan')]}}")
    print(f"执行结果：{res}\n")

    print("==========最终的消息列表=============")
    for msg in res["messages"]:
        print(f"{msg.type}:{msg.content}")

if __name__ == '__main__':
    run_demo()