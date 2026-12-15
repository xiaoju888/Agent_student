"""
条件边的核心特点：
1.动态路由，运行时决定查询
2.依靠全局state做判断
3.一条条件边一次默认选择一条分支
4.路由函数也可以返回节点名称列表，实现多分支并行
5.条件边本身不是节点

"""
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
#Literal用于给路由函数做返回值类型约束，限定只能返回指定字符串
from typing import Literal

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


#定义条件边路由函数
def route_condition(state:GraphState)->Literal["node_b_alias","node_c_alias"]:
    if state["value"] % 2==0:
        return "node_b_alias"
    else:
        return "node_c_alias"

def main():
    builder = StateGraph(GraphState)

    builder.add_node("node_a",node_a)
    builder.add_node("node_b",node_b)
    builder.add_node("node_c",node_c)

    #添加普通有向边
    builder.add_edge(START,"node_a")
    #添加条件边
    builder.add_conditional_edges(
        "node_a",
        route_condition,
        {
            "node_b_alias":"node_b",
            "node_c_alias":"node_c"
        }
    )
    #添加结束边
    builder.add_edge("node_b",END)
    builder.add_edge("node_c",END)

    graph = builder.compile()

    print("输入偶数的值！！！")
    result = graph.invoke({"value": 2})
    print("执行结果：",result)

    print("输入奇数的值：")
    result = graph.invoke({"value": 1})
    print("执行结果：",result)

if __name__ == '__main__':
    main()