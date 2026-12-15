from typing import List,Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
#原生加法运算符函数，这里不是数字相加 是列表拼接函数
import operator

#1.定义图状态结构体
class GraphState(TypedDict):
    data:Annotated[List,operator.add]

#2.定义图节点：
def node_1(state:GraphState):
    print("=-====进入node_1=======")
    print("更新前：state：",state)
    return {"data":[1,2]}

#第二个业务点：遵循完全相同的节点函数规范
def node_2(state:GraphState):
    print("=-====进入node_2=======")
    print("更新前：state：",state)
    return {"data":[3,4]}

#3.构建状态图流水线
builder = StateGraph(GraphState)

#向图中注册节点：
builder.add_node("node_1",node_1)
builder.add_node("node_2",node_2)

#定义边
builder.add_edge(START,"node_1")
builder.add_edge("node_1","node_2")
builder.add_edge("node_2",END)

graph = builder.compile()

#调用执行状态图
result = graph.invoke({"data": [0, 1]})
print("========最终完整的state============")
print(result)


print("===========字符串连接===============")
"""
 只要状态通过Annotated[类型,operator.add]声明，当多个节点先后更新同一个字段的时候，不再用新内容覆盖旧内容，而是执行+合并操作
 列表执行列表相加，字符串执行字符串相加 数字执行 数字相加 
字符串拼接注意事项：
1.拼接会严格按照顺序执行
2.注意空格、标点符号
"""

class GraphStatestr(TypedDict):
    text:Annotated[str,operator.add]

def node_one(state:GraphStatestr):
    print("=====进入 node_one=======")
    print("更新前text：",state["text"])
    return {"text":" Hello "}

def node_two(state:GraphStatestr):
    print("=====进入 node_one=======")
    print("更新前text：",state["text"])
    return {"text":" World!!!"}

builder2 = StateGraph(GraphStatestr)
builder2.add_node("node1",node_one)
builder2.add_node("node2",node_two)

builder2.add_edge(START,"node1")
builder2.add_edge("node1","node2")
builder2.add_edge("node2",END)

graph2 = builder2.compile()

result = graph2.invoke({"text": "ZhangSan"})
print("===========字符串拼接结果=========")
print(result["text"])

print("================数值累加=============")
"""
数值累加的注意事项：
1.只能同类型相加
2.区分串行与并行：
串行：先后累加，结果唯一
并行是多个节点同时更新count，依然全部求和，加法满足交换律，顺序不影响最终的总和

注意：数值累加和字符串拼接的区别：
字符串并行拼接会出现顺序错乱，但是数字加法 顺序怎么变 结果都是一样的 不影响总和
所以数值累加场景，串行、并行都可以放心使用，不存在顺序错乱的问题

注意：每次节点返回的是增量，不要返回最终的总和
想要+5 {"count":5}
{"count":15}
"""

class GraphStateint(TypedDict):
    count:Annotated[int,operator.add]

#定义节点
def node_a(state:GraphStateint):
    print("===进入node1，增量+5")
    return {"count":5}
def node_b(state:GraphStateint):
    print("==进入node2，增量 +3")
    return {"count":3}


builder3 = StateGraph(GraphStateint)

builder3.add_node("node1",node_a)
builder3.add_node("node2",node_b)

builder3.add_edge(START,"node1")
builder3.add_edge("node1","node2")
builder3.add_edge("node2",END)

graph3 = builder3.compile()

result = graph3.invoke({"count": 100})
print("最终的结果：",result)