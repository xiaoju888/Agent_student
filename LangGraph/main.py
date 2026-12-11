from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator


# 自定义整数类型
class MulInt(int):
    def __new__(cls, value=1):
        return super().__new__(cls, value)


# 定义状态结构
class MulStateGraph(TypedDict):
    multi: Annotated[MulInt, operator.mul]


def node1(state):
    return {"multi": 2}


def node2(state):
    return {"multi": 3}


builder = StateGraph(MulStateGraph)

builder.add_node("node1", node1)
builder.add_node("node2", node2)

builder.add_edge(START, "node1")
builder.add_edge("node1", "node2")
builder.add_edge("node2", END)

graph = builder.compile()

res = graph.invoke({"multi": 10})

print(res)