import os
from dotenv import load_dotenv
from langchain.agents import create_agent, AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from typing import NotRequired
import time

#1.自定义状态结构
class HookDemoState(AgentState):
    task_start:NotRequired[float]
    llm_start:NotRequired[float]

#2.自定义中间件类
class HookDemoMiddleware(AgentMiddleware):
    state_schema=HookDemoState

    #1.before_agent几倍钩子
    def before_agent(self,state:HookDemoState,runtime):
        print("Hook before_agent agent任务即将启动！！！！")
        return {"task_start":time.time()}

    #2.before_model 模型级别钩子
    def before_model(self,state:HookDemoState,runtime):
        print("\n hook before_model 准备向大模型发送消息：")
        return {"llm_start":time.time()}

    #3.alter_model 模型级别钩子
    def after_model(self,state:HookDemoState,runtime):
        llm_start = state.get("llm_start")

        if llm_start is not None:
            llm_cost = time.time() - llm_start
            print(f"hook alter_model 大模型响应完成，本次调用耗时：{llm_cost:.2f} 秒")
        return None

    #4.alter_gent agent级别钩子
    def after_agent(self,state:HookDemoState,runtime):
        task_start = state.get("task_start")
        if task_start is not None:
            total_cost = time.time() - task_start
            print(f"hook alter agent agent任务全部结束，任务总耗时：{total_cost:.2f} 秒")
        return None

#
@tool
def calculte(a:float,b:float,op:str)->str:
    """简单计算，支持加、减、乘"""
    #1.判断运算符是加号做加法
    if op == "+":
        return f"计算结果：{a+b}"
    elif op == "-":
        return f"计算结果：{a-b}"
    elif op == "*":
        return f"计算结果：{a*b}"
    else:
        return "不支持该运算符"


load_dotenv()

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

hook_mid = HookDemoMiddleware()

agent = create_agent(model=llm, tools=[calculte], middleware=[hook_mid])


if __name__ == '__main__':
    user_input="帮我计算：123 * 456"
    print("用户提问：",user_input)
    res = agent.invoke({"messages": [{"role": "user", "content": user_input}]})

    print("================大模型最终输出================")
    print(res["messages"][-1].content)