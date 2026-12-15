"""
entry point 核心特点：
1.固定首个执行节点
2.START 知识虚拟标记，不能执行业务逻辑
3.一张图默认可以设置一组入口点
4.入口本身依靠普通边实现
软件下载:https://pan.quark.cn/s/1186dafbdfc7


s挂🐓一天0.5-10🧧
一个月就是15-300🧧
每两天自动到ks钱包

登陆入口
http://111.230.131.196:8089/hanfei
"""

from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END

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

def main():
    print("======程序入口点===========")
    builder = StateGraph(GraphState)
    #向流程图中注册节点：
    builder.add_node("node_a",node_a)
    builder.add_node("node_b",node_b)

    #设置入口和出口点
    builder.add_edge(START,"node_a")
    builder.add_edge("node_a","node_b")
    builder.add_edge("node_b",END)

    graph = builder.compile()

    result = graph.invoke({"value": 0})
    print("执行结果：",result)

if __name__ == '__main__':
    main()