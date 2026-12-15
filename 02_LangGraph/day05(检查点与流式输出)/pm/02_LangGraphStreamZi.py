from typing import TypedDict
from langgraph.graph import START,StateGraph,END

#1.定义子图状态
class SubgraphState(TypedDict):
    foo:str
    bar:str

#定义子图节点
def subgraph_node_1(state:SubgraphState):
    print(f"执行子图节点1，当前状态：{state}")
    return {"bar":"bar"}
def subgraph_node_2(state:SubgraphState):
    print(f"执行子图节点2，当前状态：{state}")
    return {"foo":state["foo"]+state["bar"]}

#定义父图状态：
class ParentState(TypedDict):
    foo:str

def node_1(state:ParentState):
    print(f"执行父图节点1，当前状态：{state}")
    return {"foo":"hi！"+state["foo"]}

#定义主函数：
def main():
    print("========langgraph子图流式传输演示=========")
    subgraph_builder = StateGraph(SubgraphState)
    subgraph_builder.add_node("subgraph_node_1",subgraph_node_1)
    subgraph_builder.add_node("subgraph_node_2",subgraph_node_2)

    subgraph_builder.add_edge(START,"subgraph_node_1")
    subgraph_builder.add_edge("subgraph_node_1","subgraph_node_2")
    subgraph_builder.add_edge("subgraph_node_2",END)

    subgraph = subgraph_builder.compile()

    builder = StateGraph(ParentState)

    builder.add_node("node_1",node_1)
    builder.add_node("node_2",subgraph)

    builder.add_edge(START,"node_1")
    builder.add_edge("node_1","node_2")
    graph = builder.compile()


    print("========1.不包含子图的常规流式输出=============")
    for chunk in graph.stream(
            {"foo":"foo"},
            stream_mode="updates"
    ):
        print(f"流式输出快：{chunk}")
    print("======2.包含子图的历史输出=========")
    for chunk in graph.stream(
            {"foo":"foo"},
        stream_mode="updates",
        subgraphs=True
    ):
        print(f"流式输出块：{chunk}")

    print("=== 3.使用values 模式包含子图输出=======")
    for chunk in graph.stream(
            {"foo":"foo"},
        stream_mode="updates",
        subgraphs=True
    ):
        print(f" 流式模块输出：{chunk}")
    print("===4.详细分析子图流式输出============")
    for chunk in graph.stream(
            {"foo":"foo"},
        stream_mode="updates",
        subgraphs=True
    ):
        namespace,data = chunk
        if namespace:
            print(f" 子图：{namespace[0]} 输出：{data}")
        else:
            print(f"父图输出：{data}")

if __name__ == '__main__':
    main()