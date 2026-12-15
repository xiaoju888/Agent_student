
from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
import os

load_dotenv(verbose=True)

#1.初始化大模型：
model = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))

#2.定义全局状态：
class State(TypedDict):
    query:str
    answer:str

#3.定义图节点：
def node(state: State):
    print("开始调用node节点：")
    llm_result = model.invoke([("user", state["query"])])
    print("llm invoke结束！！！")
    return {"answer":llm_result}

#4.主函数
def main():
    graph = StateGraph(state_schema=State).add_node(node).add_edge(START,"node").compile()

    inputs={"query":"帮我生成一个300字道歉信，主题：昨晚回家，抽了颗烟"}
    for chunk,metadata in graph.stream(inputs,stream_mode="messages"):
        print(chunk.content,end="")
if __name__ == '__main__':
    main()