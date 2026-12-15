"""
command的用法：
Command(update={"字段",新值},goto="节点名称")

"""
from langgraph.graph import StateGraph ,START,END
from sympy.polys.matrices import rref
from typing_extensions import TypedDict
from typing import Annotated
from langgraph.types import Command

class AgentState(TypedDict):
    messages:Annotated[list,lambda x,y:x+y]
    current_agent:str
    task_completed:bool

#1.定义决策代理节点
def decision_agent(state:AgentState)->Command[AgentState]:
    print("=======执行节点：decision_agent=======")

    #读取全局消息列表 通过三元表达式判断：消息列表不为空，则最后一套消息；为空赋值空字符串 防止列表索引报错
    last_message = state["messages"][-1] if state["messages"] else ""
    print(f"最新的消息：{last_message}")

    #判断消息内容 执行分支
    if "数学" in last_message:
        return Command(
            update={
                "messages":[("system","路由到数学代理")],
                "current_agent":"math_agent",
            },
            goto="math_agent"
        )
    elif "翻译" in last_message:
        return Command(
            update={
                "messages":[("system","路由到翻译代理")],
                "current_agent":"translation_agent",
            },
            goto="translation_agent"
        )
    return Command(
        update={
            "messages":[("system","任务完成")],
            "task_completed":True
        },
        goto=END
    )

#数学代理节点
def math_agent(state:AgentState)->Command[AgentState]:
    print("====执行节点：math_agent=====")
    result = "2+2=4"
    print("计算结果：",result)

    #构造command 把计算结果写入到消息 跳转回决策代理
    return Command(
        update={
            "messages":[("assistant",f"数学计算结果：{result}")],
            "current_agent":"decision_agent",
        },
        goto="decision_agent"
    )

#翻译代理节点
def translation_agent(state: AgentState) -> Command[AgentState]:
    print("====执行节点：translation_agent=====")
    translation = "Hello-->你好"
    print("计算结果：", translation)

    # 构造command 把计算结果写入到消息 跳转回决策代理
    return Command(
        update={
            "messages": [("assistant", f"翻译结果：{translation}")],
            "current_agent": "decision_agent",
        },
        goto="decision_agent"
    )

#定义主函数：初始化图、执行测试
def main():
    print("=========Command 基础演示============")
    builder = StateGraph(AgentState)

    builder.add_node("decision_agent",decision_agent)
    builder.add_node("math_agent",math_agent)
    builder.add_node("translation_agent",translation_agent)

    #设置工作流入口 start 执行完之后 第一个执行 decision_agent
    builder.add_edge(START,"decision_agent")

    graph = builder.compile()
    print("测试1：数学任务")
    initial_state={
        "messages":[("user","我要计算数学题")],
        "current_agent":"user",
        "task_completed":False
    }
    print("初始状态：",initial_state)
    result = graph.invoke(initial_state)
    print("最终的状态：",result)
    print("="*150)
    print("测试2：翻译任务")
    initial_state={
        "messages":[("user","我要翻译文本")],
        "current_agent":"user",
        "task_completed":False
    }
    print("初始状态：",initial_state)
    result = graph.invoke(initial_state)
    print("最终的状态：",result)
    print("="*150)
    initial_state={
        "messages":[("user","你好")],
        "current_agent":"user",
        "task_completed":False
    }
    print("初始状态：",initial_state)
    result = graph.invoke(initial_state)
    print("最终的状态：",result)

if __name__ == '__main__':
    main()