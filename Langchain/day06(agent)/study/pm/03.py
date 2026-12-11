from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware,HumanInTheLoopMiddleware
from dotenv import load_dotenv
import os
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import HumanMessages
#内存版的检查点存储，也就是会话存储，作用：同一个thread_id下多次incoke调用可以共享, 可以累计对话历史

#加载env环境
load_dotenv()

#自定义z装饰器，模拟高危工具， 模拟用户删除数据，执行前进行限制
@tool
def delete_user_data(user_id:str)->str:
    """
        删除指定用户的业务数据
        参数user_id 用户的编号
    """ 
    return f"执行成功，已删除用户id为{user_id}的用户全部的业务数据！！！"

# 模拟定义一个普通的查询工具
@tool
def query_user_info(user_id:str)-> str:
    """查询用户信息，只读操作，没有其他风险"""
    return f"用户{user_id} 姓名：张三，状态正常"

#加载env环境
load_dotenv()

#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2
)

#创建人工审核中间件
hitl_middleware = HumanInTheLoopMiddleware(interrupt_on={"delete_user_data": True},
                                      description_prefix="高危操作，需要人工确认！！！")

#创建agent
agent = create_agent(
    model = llm_ai,
    tools = [delete_user_data,query_user_info],
    middleware=hitl_middleware,
    system_prompt=("你是计算机ai助手，用户要求删除数据的时候，调用delete_user_data工具执行，不反问用户是否确认，因为这次调用会先进入人工审批流程，有审批人决定是否放行"),
)

config = {
    "configurable":{
        "thread_id":"hitl_demo_001"
    }
}

def show_review_request(resp:dict)->bool:
    interrupts = resp.get("__interrupt__")