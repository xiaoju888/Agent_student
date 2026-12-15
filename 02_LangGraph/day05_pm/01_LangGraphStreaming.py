from typing import TypedDict
from langgraph.graph import StateGraph,START,END


#1.定义状态
class State(TypedDict):
    question:str
    answer:str
    confidence:float
    steps:list

#定义节点：
def think(state:State)->State:
    question = state["question"]
    steps = [f"分析问题：{question} 的检索相关知识，形成初步答案！！！"]
    return {"steps": steps}

def respond(state:State)->State:

    question = state["question"]

    #判断用户提问内容是否包含关键词
    if "天气" in question:
        answer="今天天气晴朗！！！"
        confidence=0.9
    elif "时间" in question:
        answer="现在是下午15:46"
        confidence=0.8
    else:
        answer="这是一个很好的问题！！！"
        confidence=0.7

    return {
        "answer": answer,
        "confidence": confidence,
    }

def reflect(state:State)->State:
    answer = state["answer"]
    confidence = state["confidence"]

    steps = state.get("steps", [])

    #向步骤列表追加一条日志，记录表本次需要校验的答案内容
    steps.append(f"验证答案：{answer}")
    steps.append(f"置信度评估：{confidence}")

    #判断置信度数组 划分答案可靠等级
    if confidence >0.8 :
        confidence="高置信度答案"
    elif confidence >0.5 :
        confidence="中等置信度答案"
    else:
        confidence="低置信度答案"

    #将本次评估结论追加到步骤列表中，完整记录反思全过程
    steps.append(f"结论：{confidence}")

    return {"steps": steps}

def main():
    builder = StateGraph(State)

    builder.add_node("think",think)
    builder.add_node("respond",respond)
    builder.add_node("reflect",reflect)

    builder.add_edge(START,"think")
    builder.add_edge("think","respond")
    builder.add_edge("respond","reflect")
    builder.add_edge("reflect",END)

    graph = builder.compile()


    print("=========langgraph多面试流式传输============")
    input_state={
        "question":"今天天气怎么样？",
        "answer":"",
        "confidence":0.0,
        "steps":[]
    }
    print("====1. 使用stream_mode=values的模式")
    print("显示每一步后的完整状态：")
    for chunk in graph.stream(input_state,stream_mode="values"):
        print(chunk)

    print("====2.使用stream_mode=updates模式")
    print("显示每一步的状态更新 ：")
    for chunk in graph.stream(input_state,stream_mode="updates"):
        print(chunk)

    print("======3.同时使用多种流模式=======")
    print("同时显示完整状态和状态更新")
    for mode,chunk in graph.stream(input_state,stream_mode=["values","updates"]):
        print(f" [{mode}]:{chunk}")
    print("======4.使用debug模式======")
    print("显示详细的调试信息")
    for chunk in graph.stream(input_state,stream_mode="debug"):
        print(chunk)
if __name__ == '__main__':
    main()