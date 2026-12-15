from langgraph.graph import StateGraph,START,END
from typing import Literal
from typing_extensions import TypedDict
#晚上 刷一会 力扣题
from langgraph.errors import GraphRecursionError

class LoopState(TypedDict):
    count:int
    result:str
    max_count:int


def node_a(state:LoopState)->dict:
    """节点A 逻辑并更新计数"""
    print(f"执行节点A，当前计数：{state['count']}")
    return {
        "count":state["count"]+1,
        "result":f"已经处理：{state['count']}次！！！",
    }

def node_b(state:LoopState)->dict:
    print(f"执行节点B，当前计数：{state['count']}")
    return {
        "count":state["count"]+1,
        "result":f"已经处理：{state['count']}次  辅助处理！！！",
    }

def route(state:LoopState)->Literal["b",END]:
    """条件路由函数，决定继续循环还是终止"""
    if state['count']>=state['max_count']:
        print(f"满足终止条件，计数：{state['count']}>={state['max_count']}，返回END")
        return END
    else:
        print(f"未满足终止条件，计数：{state['count']}<{state['max_count']} 返回B")
        return "b"


builder = StateGraph(LoopState)

builder.add_node("a",node_a)
builder.add_node("b",node_b)

#搭建拓扑边关系
builder.add_edge(START,"a")
builder.add_conditional_edges("a",route)
builder.add_edge("b","a")

graph = builder.compile()

print("=======开始执行工作流=========")
try:
    result = graph.invoke(input={"count": 0, "result": "", "max_count": 3, }, config={"recursion_limit": 6})

    print("=======执行结果---------")
    print(result)
except GraphRecursionError as e:
    print("递归错误：",e)