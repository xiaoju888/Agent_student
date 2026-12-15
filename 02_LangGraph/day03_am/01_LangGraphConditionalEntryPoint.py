"""
条件入口点核心特点：
1.在工作流启动瞬间就支持分支
2.判断依据来自初始传入的state
3.entry_condition只是路由波函数，不是业务节点
4.多条件分支最终可以汇聚

"""
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
from typing import Literal

#1.定义流程图状态结构体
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
def node_d(state:GraphState):
    print("====执行节点D====")
    return {"value":state["value"]+10,"step":"D执行完毕！！！"}


#定义条件入口路由函数
def entry_condition(state:GraphState)->Literal["node_a","node_d"]:
    if state.get("value",0)>5:
        return "node_d"
    else:
        return "node_a"

def main():
    print("===========条件入口演示=========")
    builder = StateGraph(GraphState)

    builder.add_node("node_a",node_a)
    builder.add_node("node_d",node_d)
    builder.add_node("node_b",node_b)

    #添加条件入口点：
    builder.add_conditional_edges(
        START,
        entry_condition,
        {
            "node_a":"node_a",
            "node_d":"node_d"
        }
    )
    #添加普通边
    builder.add_edge("node_a","node_b")
    builder.add_edge("node_d","node_b")
    builder.add_edge("node_b",END)

    graph = builder.compile()

    print("=========第一次测试：初始值 小于5：")
    result = graph.invoke({"value": 3})
    print(f"执行结果：{result}")

    print("=========第二次测试：初始值：大于5：")
    result2 = graph.invoke({"value": 10})
    print(f"执行结果：{result2}")

if __name__ == '__main__':
    main()