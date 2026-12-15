from typing import Optional,Literal,TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph,START,END
from langgraph.types import Command,interrupt

#1.定义工作流状态
class ReviewState(TypedDict):
    generated_text:str

#2.审阅节点
def review_node(state:ReviewState):
    updated = interrupt({"instruction": "请审阅并编辑以下内容", "content": state["generated_text"]})
    print("执行节点：review_node")
    print(f"当前文本内容：{state['generated_text']}")
    print("工作流暂停：等待用户审阅和编辑。....")

    #触发工作流中断


    print(f"收到编辑后的内容：{updated}")
    return {'generated_text':updated}

def main():
    print("=========langgraph 审阅和编辑工作流演示==========")
    builder = StateGraph(ReviewState)
    builder.add_node("review",review_node)
    builder.add_edge(START,"review")
    builder.add_edge("review",END)

    checkpointer = MemorySaver()

    graph = builder.compile(checkpointer=checkpointer)

    config={"configurable":{"thread_id":"review-1001"}}

    #定义初始状态 并执行图
    initial = graph.invoke({"generated_text": "这是起始草稿内容"}, config=config)

    print(f"工作流中断信息：{initial['__interrupt__']}")

    print("=2.模拟用户审阅和编辑过程。...")
    interrupt_value = initial["__interrupt__"][0].value
    print("指导说明：",interrupt_value["instruction"])
    print("原文内容：",interrupt_value["content"])

    edited_text = input("\n请输入编辑后的内容：\n").strip()

    final_state = graph.invoke(Command(resume=edited_text), config=config)

    print("最终状态：",final_state)
    print("最终文本内容：",final_state["generated_text"])

if __name__ == '__main__':
    main()