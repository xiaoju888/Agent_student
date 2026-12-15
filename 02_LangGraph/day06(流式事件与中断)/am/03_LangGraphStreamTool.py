from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.config import get_stream_writer
from langchain.tools import tool


#1.定义工具函数
@tool
def query_database(query:str)->str:
    """查询数据库工具"""
    #在工具运行上下文内部，获取流式写入writer对象
    writer = get_stream_writer()

    #调用writer推送一条自定义事件消息
    writer({"data":"开始查询数据库","type":"info"})
    writer({"data":"Retrieved 0/100 records","type":"progress"})
    writer({"data": "Retrieved 50/100 records", "type": "progress"})
    writer({"data": "Retrieved 100/100 records", "type": "progress"})
    writer({"data": "查询完成！！！", "type": "info"})

    return f"查询：'{query}'的结果，找到25条匹配的记录！！！！"

class GraphState(TypedDict):
    query:str
    result:str


def create_graph_with_tool():
    """创建使用工具的图"""
    def tool_node(state:GraphState)->GraphState:
        result = query_database.invoke(state["query"])
        return {"result":result}

    builder = StateGraph(GraphState)
    builder.add_node("tool_node",tool_node)
    builder.add_edge(START,"tool_node")
    builder.add_edge("tool_node",END)

    return builder.compile()

def graph_api_demo():
    print("=======LangGraph Graph API 中的自定义数据流式传输演示===========")
    graph = create_graph_with_tool()

    inputs={"query":"产品信息","result":""}

    print("====从工具流中传输自定义数据=======")
    for mode,chunk in graph.stream(inputs,stream_mode=["custom","updates"]):
        if mode == "custom":
            print(f"[自定义数据]：{chunk}")
        elif mode == "updates":
            print(f"[状态更新]：{chunk}")

def main_demo():
    graph_api_demo()
    print("说明：")
    print("1.自定义数据流允许从节点或者工具内部发送用户定义的数据")
    print("2.使用get_stream_writer 获取流写入器")
    print("3.可以发送进度更新、日志消息等任何自定义数据")
    print("4.在流式传输时设置：stream_mode=custom 或报货custom 的模式列表")

if __name__ == '__main__':
    main_demo()