#1.定义工作流状态：
from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.config import get_stream_writer


class State(TypedDict):
    query:str
    answer:str
    progress:list

#2.自动你故意流式节点
def node_with_custom_streaming(state: State)->State:
    #1.获取流写入器以发送自定义数据
    writer = get_stream_writer()
    #发送自动你故意消息
    writer({"custom_key":"开始处理查询"})
    writer({"progress":"步骤1：分析查询内容","status":"running"})
    #读取输入状态：
    query = state["query"]
    result = f"处理结果：{query.upper()}"

    #继续推送多条自定义进度消息
    writer({"progress":"步骤2：生成结果","status":"running"})
    writer({"progress": "步骤3：生成结果", "status": "completed"})
    writer({"custom_key": "查询处理完成！！！"})

    return {
        "answer":result,
        "progress":state.get("progress",[])+["处理完成"],

    }

def main():
    graph = (StateGraph(State).add_node("node_with_custom_streaming", node_with_custom_streaming).add_edge(START,
                                                                                                              "node_with_custom_streaming").add_edge(
        "node_with_custom_streaming", END).compile())
    inputs={"query":"Hello World","answer":"","progress":[]}

    print("=======1.使用custom流模式========")
    for chunk in graph.stream(inputs,stream_mode="custom"):
        print(f"自定义数据块：{chunk}")

    print("========2.使用updates流模式====")
    for chunk in graph.stream(inputs,stream_mode="updates"):
        print(f"状态更新：{chunk}")
    print("========3.使用updates流和custom流模式====")
    for mode, chunk in graph.stream(inputs,stream_mode=["updates","custom"]):
        print(f"{mode}： {chunk}")

if __name__ == '__main__':
    main()