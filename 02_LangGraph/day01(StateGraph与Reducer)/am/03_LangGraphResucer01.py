from typing import List

from grpc._cython.cygrpc import PrivateKeySignatureAlgorithm
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END

#1.定义全局状态
class DefaultReducerState(TypedDict):
    foo:int
    bar:List[str]

#2.定义node_default_1节点函数
def node_default_1(state:DefaultReducerState) -> dict:
    """节点1：只修改foo字段"""
    return {"fool":2}
#3.定义node_default_2节点函数
def node_default_2(state:DefaultReducerState) -> dict:
    return {"bar":["bye"]}

#定义主函数
def run_demo():
    print("====1. 默认reducer 覆盖更新 演示：")
    builder = StateGraph(DefaultReducerState)

    #2.增加节点
    builder.add_node("node1",node_default_1)
    builder.add_node("node2",node_default_2)
    #定义源节点、、目标节点
    builder.add_edge(START,"node1")
    builder.add_edge("node1","node2")
    builder.add_edge("node2",END)

    graph = builder.compile()
    #1.invoke传入初始状态：
    result = graph.invoke({"foo": 1, "bar": ["hi"]})
    print(f"初始状态：{{'foo': 1, 'bar': ['hi']}}")
    print(f"执行结果：{result}\n")

if __name__ == '__main__':
    run_demo()