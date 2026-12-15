from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END

class SimpleState(TypedDict):
    value:int
    messages:Annotated[list,lambda x,y:x+y]

#节点函数：
def node_a(state:SimpleState)->dict:
    print("====执行节点A====")
    return {
        "value":state["value"]+1,
        "messages":[("system","执行了节点A")],
    }

def node_b(state:SimpleState)->dict:
    print("====执行节点B====")
    return {
        "value":state["value"]*2,
        "messages":[("system","执行了节点B")]
    }

def node_c(state:SimpleState)->dict:
    print("====执行节点C====")
    return {
        "value":state["value"]+10,
        "messages":[("system","执行了节点C")]
    }

def main():
    print("=========简单的可视化演示----------")
    builder = StateGraph(SimpleState)

    builder.add_node("node_a",node_a)
    builder.add_node("node_b",node_b)
    builder.add_node("node_c",node_c)

    #添加流向边，定义节点执行顺序
    builder.add_edge(START,"node_a")
    builder.add_edge("node_a","node_b")
    builder.add_edge("node_b","node_c")
    builder.add_edge("node_c",END)

    graph = builder.compile()

    #获取图元数据对象
    graph_structure = graph.get_graph()

    print("======1. Mermaid 图表的代码：")
    mermaid_code = graph_structure.draw_mermaid()
    print(mermaid_code)

    print("========2，ASCII 文本可视化")
    ascii_graph = graph_structure.draw_ascii()
    print(ascii_graph)

    print("3.执行图：")
    initial_state={
        "value":5,
        "messages":[]
    }
    print(initial_state)
    result = graph.invoke(initial_state)
    print(result)

if __name__ == '__main__':
    main()