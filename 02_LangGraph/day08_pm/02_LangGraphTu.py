from typing import Annotated
from langchain.chat_models import init_chat_model
from typing_extensions import TypedDict
from langchain_core.messages import (BaseMessage,HumanMessage,SystemMessage,RemoveMessage)
from langgraph.graph import StateGraph,START,END,add_messages
from langgraph.checkpoint.memory import InMemorySaver
import os
from dotenv import load_dotenv
load_dotenv()

llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))


#模式A：父子图状态完全独立
#1.d定义主图状态：
class MainGraphState(TypedDict):
    raw_text:str
    final_result:str
#2.子图状态：完全独立、字段和主图不一样 没有共用通道
class TextProcessSubState(TypedDict):
    input_text:str
    cleaned_text:str
    polished_text:str

#模式A 子图节点
#1.简单本文清洗
def text_clean_node(state:TextProcessSubState):
    print("==[子图A] 执行文本清洗")
    clean_text = state["input_text"].strip().replace("  ", " ")
    return {"cleaned_text":clean_text}
#2.节点2 ：调用LLM润色文本
def text_polish_node(state:TextProcessSubState):
    print("【子图A】 执行LLM文本润色")
    prompt=f"润色下面这段话，语句通顺简洁，不要额外解释：{state['cleaned_text']}"
    resp = llm.invoke([HumanMessage(content=prompt)])
    return {"polished_text":resp.content}
#构建独立状态子图
def build_subgraph():
    builder = StateGraph(TextProcessSubState)

    builder.add_node("clean",text_clean_node)
    builder.add_node("polish",text_polish_node)

    builder.add_edge(START,"clean")
    builder.add_edge("clean","polish")
    builder.add_edge("polish",END)
    return builder.compile()

#主图节点：内部调用独立子图，手动转换状态：
def main_node_call_subgraph(state:MainGraphState,subgraph):
    print("========【主图】 调用独立状态子图=============")
    sub_input={"input_text":state["raw_text"]}
    sub_out = subgraph.invoke(sub_input)
    return {"final_result":sub_out["polished_text"]}

#构建模式A主图 节点内调用独立子图
def build_parent_graph_isolated(subgraph):
    builder = StateGraph(MainGraphState)

    def wrapper(state):
        return main_node_call_subgraph(state,subgraph)
    builder.add_node("process_text",wrapper)
    builder.add_edge(START,"process_text")
    builder.add_edge("process_text",END)
    return builder.compile(checkpointer=InMemorySaver())

#模式B：父子图共享状态：
class SharedGraphState(TypedDict):
    raw_text:str
    cleaned_text:str
    final_result:str

#模式B 共享状态子图节点
def shared_clean_node(state:SharedGraphState):
    print("【子图B】 共享状态：文本清洗==============")
    clean_txt = state["raw_text"].strip().replace("  ", " ")
    return {"cleaned_text":clean_txt}
def shared_polish_node(state:SharedGraphState):
    print("【子图B】共享状态：LLM润色")
    prompt = f"润色文本，简洁通顺{state['cleaned_text']}"
    resp = llm.invoke([HumanMessage(content=prompt)])
    return {"final_result":resp.content}
def build_shared_subgraph():
    builder = StateGraph(SharedGraphState)
    builder.add_node("shared_clean",shared_clean_node)
    builder.add_node("shared_polish",shared_polish_node)
    builder.add_edge(START,"shared_clean")
    builder.add_edge("shared_clean","shared_polish")
    builder.add_edge("shared_polish",END)

    return builder.compile()
def build_parent_graph_shared(subgraph):
    builder = StateGraph(SharedGraphState)
    builder.add_node("text_process_subgraph",subgraph)

    builder.add_edge(START,"text_process_subgraph")
    builder.add_edge("text_process_subgraph",END)
    return builder.compile(checkpointer=InMemorySaver())

#定义演示入口：
def demo_isolated_subgraph():
    print("=== 演示模式A：独立状态子图：节点内调用 invoke")
    subgraph = build_subgraph()
    parent_graph = build_parent_graph_isolated(subgraph)

    config={"configurable":{"thread_id":"demo01"}}
    input_data={"raw_text":"   今天天气很好     想要去外面旅行游玩"}
    result = parent_graph.invoke(input_data, config=config)
    print("===开启 subgraphs=True 流式查看子图节点内部事件=============")
    for chunk in parent_graph.stream(input_data, config=config,subgraphs=True):
        print(f"流式分片：{chunk}")
def demo_shared_subgraph():
    print("====演示模式B:共享状态子图：add_node直接挂载子图")
    subgraph = build_shared_subgraph()
    parent_graph = build_parent_graph_shared(subgraph)
    config = {"configurable": {"thread_id": "demo02"}}
    input_data={"raw_text":"  大数据学习路线比较复杂   需要循序渐进的联系  "}
    result = parent_graph.invoke(input_data, config=config)
    print("模式最终的结果：",result["final_result"])

    for chunk in parent_graph.stream(input_data, config=config, subgraphs=True):
        print(f"流式分片：{chunk}")
if __name__ == '__main__':
    demo_isolated_subgraph()
    demo_shared_subgraph()


"""
模式A节点内invoke子图(独立状态) 对比 模式B：add_mode挂载子图(共享状态)区别
状态空间：
    模式A：
        父子互相隔离，两套状态
    模式B：
        共用同一份父图状态
字段转换上：
    模式A：
        必须手写胶水代码映射
    模式B：
        无需转换，自动续写
checkpoint命名空间：
    模式A：
        子图拥有独立的namespace
    模式B：
        子图复用父图的命名空间
中断恢复：
    模式A：
        子图一旦执行失败，整个父图节点需要重跑
    模式B：
        仅重跑子图内部失败节点
复用能力上：
    模式A：
        子图通用，可以给任意主图调用
    模式B：
        强耦合，智能搭配同结构状态父图
stream默认行为：
    模式A：
        子图内部默认不可见
    模式B：
        子图节点天然可以追溯
"""