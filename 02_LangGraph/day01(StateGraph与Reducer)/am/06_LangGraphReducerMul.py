from typing import List,Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
#原生加法运算符函数，这里不是数字相加 是列表拼接函数
import operator


class MulStateGraph(TypedDict):
    text :Annotated[str,operator.mul]

def node1(state):
    return {"text": 2}

# def node2(state):
#     return {"multi": "a"}


builder = StateGraph(MulStateGraph)

builder.add_node("node1",node1)
# builder.add_node("node2",node2)

builder.add_edge(START,"node1")
# builder.add_edge("node1","node2")
builder.add_edge("node1",END)

graph = builder.compile()

res = graph.invoke({"text": "HI"})

print(res)