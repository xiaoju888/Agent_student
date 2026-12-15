import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langgraph.types import Command
#内存版的检查点存储， 也就是会话存储器 作用：同一个thread_id下多次invoke调用可以共享 累计历史对话
from langgraph.checkpoint.memory import InMemorySaver




#1.定义装饰器 定义高危模拟工具 模拟删除用户数据
@tool
def delete_user_data(user_id:str)->str:
    """
    删除指定用户的业务数据
    参数user_id 用户编号
    :param user_id:
    :return:
    """
    return f"执行成功：已经删除id={user_id}的用户全部的业务数据！！！"

#定义一个普通查询工具
@tool
def query_user_info(user_id:str)->str:
    """查询用户信息，只读操作。没有风险"""
    return f"用户{user_id} 姓名：张三，状态正常"

load_dotenv(verbose=True)

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))


#创建人工审核中间件
hitl_middleware = HumanInTheLoopMiddleware(interrupt_on={"delete_user_data": True},
                                      description_prefix="高危操作，需要人工确认！！！")

agent = create_agent(
    model=llm,
    tools=[delete_user_data, query_user_info],
    system_prompt=(
    "你是运维助手。用户要求删除数据的时候，直接调用 delete_user_data 工具去执行，不要反问用户是否确认，因为这次调用会先进入人工审批流程，由审批人决定是否放行"),

    middleware=[hitl_middleware], checkpointer=InMemorySaver())


config={"configurable":{"thread_id":"hitl-demo-001"}}

def show_review_request(resp:dict)-> bool:
    interrupts = resp.get("__interrupt__")
    if not interrupts:
        print("本次没有需要人工审核的操作，agnet直接给出的答案：")
        print(resp["messages"][-1].content)
        return False
    request = interrupts[0].value
    for action in request["action_requests"]:
        print(f"待审核操作，工具={action['name']}，参数={action['args']}")
    for review in request["review_configs"]:
        print(f"该操作允许的审批选项：{review["allowed_decisions"]}")
    return True


if __name__ == '__main__':
    print("==============发起请求 帮我删除id为u1001的用户数据")
    res = agent.invoke(
        {"messages": [{"role": "user", "content": "帮我删除id为u1001的用户数据"}]},
        config=config)

    blocked = show_review_request(res)

    if blocked:
        print("==========人工决定 统一执行---------")
        res2 = agent.invoke(
            # 参数：approve：同意 edit 改别的参数  reject：拒绝
            Command(resume={"decisions": [{"type": "approve"}]}),
            config=config
        )
        print(f"审核通过后的最终结果：{res2["messages"][-1].content}")

    print("=-==================演示人工拒绝==============")
    res3 = agent.invoke({"messages": [{"role": "user", "content": "帮我删除id为u1002的是用户数据"}]}, config=config)

    show_review_request(res3)
    if blocked:
        print("==========人工决定 统一执行---------")
        res4 = agent.invoke(
            # 参数：approve：同意 edit 改别的参数  reject：拒绝
            Command(resume={"decisions": [{"type": "reject","messages":"线上数据禁止直接删除，请走工单的流程！！1"}]}),
            config=config
        )
        print(f"审核通过后的最终结果：{res4["messages"][-1].content}")