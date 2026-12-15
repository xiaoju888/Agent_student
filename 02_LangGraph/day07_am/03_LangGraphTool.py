from typing import Optional,Literal,TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph,START,END
from langgraph.types import Command,interrupt
from langchain.tools import tool


class AgentState(TypedDict):
    messages:list[dict]

#2.定义工具函数
@tool
def send_email(to:str,subject:str,body:str):
    """
    发邮件给收件人。
    args：
    :param to:收件人邮箱地址
    :param subject: 邮件主题
    :param boy: 邮件正文
    :return: 发送消息信息
    """
    print("===执行工具：send_email")
    print(f"收件人：{to}")
    print(f"主题：{subject}")
    print(f"正文：{body}")

    #在工具内部触发中断
    response = interrupt(
        {"action": "send_email", "to": to, "subject": subject, "body": body, "messages": "是否批准发送此邮件？"})

    if response.get("action") == "approve":
        final_to = response.get("to", to)
        final_subject = response.get("subject", subject)
        final_body = response.get("body", body)

        #模拟执行发送邮件的逻辑
        print(f"[send_email] to={final_to}, subject={final_subject}, body={final_body}")
        return f"邮件已经发送至：{final_to}"
    return "用户取消了邮件的发送！！！！"

#定义代理节点
def agent_node(state:AgentState):
    print("执行节点：agent_node")

    #模拟LLM决策逻辑，判断是否需要调用工具
    if len(state["messages"])==1:
        #模拟大模型生成标准工具调用结构
        tool_call={
            "name":"send_email",
            "arguments":{
                "to":"zhangsan@qq.com",
                "subject":"会议安排",
                "body":"你好，我想安排一个会议讨论项目进展。"
            }
        }
        try:
            # 调用send_email工具
            result = send_email.invoke(tool_call["arguments"])
            return {
                "messages": state["messages"] + [
                    {"role": "assistant", "content": f"调用工具：{tool_call['name']}"},
                    {"role": "tool", "name": tool_call["name"], "content": result}
                ]
            }
        except Exception as e:
            raise  e
    else:
        return {
            "messages": state["messages"]
        }

def main():
    print("====langgraph工具中断演示============")
    builder = StateGraph(AgentState)

    builder.add_node("agent",agent_node)

    builder.add_edge(START,"agent")
    builder.add_edge("agent",END)

    checkpointer = MemorySaver()

    graph = builder.compile(checkpointer=checkpointer)


    config={"configurable":{"thread_id":"zhangsan-email-workflow"}}

    print("=======1.启动邮件发送工作流===========")
    initial = graph.invoke({"messages": [{"role": "user", "content": "请发送邮件给zhangsan@qq.com 关于会议安排"}]},
                          config=config)

    print(f"工作流中断信息：{initial['__interrupt__']}\n")

    print("2.模拟用户审批过程：")

    interrupt_value = initial["__interrupt__"][0].value
    print("操作：",interrupt_value["action"])
    print("消息：",interrupt_value["messages"])
    print("收件人：",interrupt_value["to"])
    print("主题：",interrupt_value["subject"])
    print("正文：",interrupt_value["body"])
    while True:
        user_input = input("\n是否批准发送邮件？(y/n)\n").strip().lower()
        if user_input in ["y","yes","是"]:
            new_subject = input("请输入新主题：直接回车保持原主题：").strip()
            if not new_subject:
                approval_response={"action":"approve"}
            else:
                approval_response={"action":"approve","subject":new_subject}
            break
        elif user_input in ["n","no","否"]:
            approval_response={"action":"reject"}
            break
        else:
            print("无效输入，请输入对应的值！！！！")
    print("==3.使用审批决定恢复工作流执行...")
    resumed = graph.invoke(Command(resume=approval_response), config=config)

    print(f"最终消息：{resumed['messages'][-1]}")

if __name__ == '__main__':
    main()