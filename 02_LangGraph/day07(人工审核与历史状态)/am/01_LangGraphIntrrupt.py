from typing import Optional,Literal,TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph,START,END
from langgraph.types import Command,interrupt


#1.定义工作流状态
class ApprovalState(TypedDict):
    action_details:str
    status:Optional[Literal["pending","approved","rejected"]]

#2.审批核心节点：
def approval_node(state:ApprovalState)->Command[Literal["proceed","cancel"]]:
    print("执行节点：approval_node")
    print(f"操作详情：{state['action_details']}")
    print("工作流暂停，等待用户审批。....")
    #触发工作流中断
    decision = interrupt({"question": "批准此操作吗？", "details": state["action_details"], })

    #恢复执行后才会运行下方的代码
    #根据人工传入的布尔值 判断下一跳节点名称
    next_node = "proceed" if decision else "cancel"
    print(f"审批决定：{"批准" if decision else "拒绝"}，路由到节点：{next_node}")

    return Command(goto=next_node)

#3.审批通过节点：
def proceed_node(state:ApprovalState):
    print("执行节点：proceed_node")
    print("操作已经被审批，正在执行....")
    return {"status":"approved"}
#4.审批拒绝节点：
def cancel_node(state:ApprovalState):
    print("执行节点：cancel_node")
    print("操作已被决绝，正在取消。...")
    return {"status":"rejected"}

#5 。定义主函数
def main():
    builder = StateGraph(ApprovalState)
    builder.add_node("approved",approval_node)
    builder.add_node("proceed",proceed_node)
    builder.add_node("cancel",cancel_node)

    builder.add_edge(START,"approved")

    builder.add_edge("proceed",END)
    builder.add_edge("cancel",END)

    checkpointer = MemorySaver()
    graph = builder.compile(checkpointer=checkpointer)

    config={"configurable":{"thread_id":"zhangsan-123"}}
    print("=1.启动审批工作流========")
    initial = graph.invoke({"action_details": "转账：500元", "status": "pending"}, config=config)
    #从返回结果中取出终端对象列表
    print(f"工作流中断信息：{initial['__interrupt__'][0]}")
    print("=2.模拟用户审批过程。...")
    interrupt_value = initial["__interrupt__"][0].value
    print("操作详情：",interrupt_value["details"])
    print("问题：",interrupt_value["question"])

    #获取用户输入 循环校验输入合法性
    user_input = input("\n请输入审批决定(y/n)").strip().lower()
    while True:
        if user_input in ["y", "yes", "是"]:
            decision = True
            break
        elif user_input in ["n", "no", "否"]:
            decision = False
            break
        else:
            print("微笑输入，请输入y/yes/是 或者 n/no/否")
    #使用用户决定恢复执行：
    resumed = graph.invoke(Command(resume=decision), config=config)

    print(f"最终状态：{resumed}")
    print(f"操作状态：{resumed['status']}")

if __name__ == '__main__':
    main()