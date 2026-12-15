"""
普通边的核心特点：
1.路线固定，没有分支判断
2.执行顺序严格串行
3.状态全局共享传递

普通边VS条件边
普通边：路线写死，没得选，串行直达
条件边：运行时执行函数判断，动态选择下一站，没可以产生分叉

"""

from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END

#1.定义流程图结构体
class GraphState(TypedDict):
    value:int
    step:str

#2.定义节点：
def node_a(state:GraphState):
    print("====执行节点A====")
    #返回状态更新
    return {"value":state["value"]+1,"step":"A执行完毕！！！"}

def node_b(state:GraphState):
    print("====执行节点B====")
    return {"value": state["value"] * 2, "step": "B执行完毕！！！"}

def node_c(state:GraphState):
    print("====执行节点C=====")
    return {"value": state["value"] - 1, "step": "C执行完毕！！！"}


def main():
    print("========普通边演示=============")
    builder = StateGraph(GraphState)

    #向流程图注册节点
    builder.add_node("node_a",node_a)
    builder.add_node("node_b",node_b)
    builder.add_node("node_c",node_c)

    builder.add_edge(START,"node_a")
    builder.add_edge("node_a","node_b")
    builder.add_edge("node_b","node_c")
    builder.add_edge("node_c",END)

    graph = builder.compile()

    result = graph.invoke({"value": 1})
    print(result)

if __name__ == '__main__':
    main()