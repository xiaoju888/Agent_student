"""
注意：
1.延迟执行 不等于 time.sleep() 睡眠等待
2.延迟节点 不等于 条件等待

#代码中如何开启延迟执行？
在add_node中，增加参数：defer=True
"""
import operator
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END

#1.定义流程图状态结构体
class State(TypedDict):
    aggregate:Annotated[list,operator.add]

#2.定义节点a
def a(state:State) :
    """
    节点A：启动分支
    """
    print(f"Adding A to state: {state["aggregate"]}")
    return {"aggregate":["A"]}

#定义节点b
def b(state:State) :
    print(f"Adding B to state: {state["aggregate"]}")
    return {"aggregate":["B"]}
def b_2(state:State) :
    print(f"Adding B_2 to state: {state["aggregate"]}")
    return {"aggregate": ["B_2"]}

def c(state:State) :
    print(f"Adding C to state: {state["aggregate"]}")
    return {"aggregate": ["C"]}

def d(state:State) :
    print(f"Adding D to state: {state["aggregate"]}")
    return {"aggregate": ["D"]}


builder = StateGraph(State)

#想图中注册所有节点：
builder.add_node("a",a)
builder.add_node("b",b)
builder.add_node("b_2",b_2)
builder.add_node("c",c)
builder.add_node("d",d,defer=True)
#定义流程有向边 搭建拓扑关系
builder.add_edge(START,"a")
builder.add_edge("a","b")
builder.add_edge("a","c")
builder.add_edge("b","b_2")
builder.add_edge("b_2","d")
builder.add_edge("c","d")
builder.add_edge("d",END)

graph = builder.compile()

print("=============开始执行工作流===========")
result = graph.invoke({})
print("-=========执行结果-------------")
print(result)