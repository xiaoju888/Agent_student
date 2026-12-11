from langchain.chat_models import init_chat_model
from langchain.agents import create_agent,AgentState
from langchain_core.tools import tool
from dotenv import load_dotenv
import os 
import time
from langchain.agents.middleware import AgentMiddleware
from typing import NotRequired
from datetime import datetime


#定义数据结构继承AgentState类 状态时间扩展
class TimeState(AgentState):
    task_start : NotRequired[float]
    llm_start : NotRequired[float]


#自定义 中间键钩子函数，
#想查看其 每个钩子函数阶段的 agent_state, 和 调用函数当前时间
class HookMiddleware(AgentMiddleware):
    state_schema = TimeState

    # 1.定义before_agent钩子，
    def before_agent(self, state: TimeState, runtime):
        print("=========agnet准备开始启动========")

        print("state:{}".format(state))
        task_start = time.time()
        normal_time = datetime.fromtimestamp(task_start)
        print("agent 启动时间为{0}".format(normal_time))
        return {"task_start":task_start}

    # 2. 定义before_model 钩子
    def before_model(self,state:TimeState, runtime):
        print("===========调用大模型准备启动=======")
        llm_start = time.time()
        normal_time = datetime.fromtimestamp
        print("查看当前的state：{}".format(state))
        return {"llm_start":llm_start}

    #3.定义after_model 钩子
    def after_model(self, state:TimeState, runtime):
        print("============大模型调用完毕！！！=====")
        llm_start = state.get("llm_start")

        if llm_start is not None:
            cost_time = time.time()-llm_start
            print("hook after_model大模型已调用完成！总耗时为{:.2f}秒".format(cost_time))

    #4. 定义after_agent钩子
    def after_agent(self,state:TimeState, runtime):
        print("==========agent执行完毕！！！=========")
        task_start = state.get("task_start")
        if task_start is not None:
            cost_agent_time = time.time() - task_start
            print("hook after_agent 总耗时为{:.2f}秒".format(cost_agent_time))


@tool
def calculte(a:float,b:float,op:str)->str:
    """计算器，用于计算两个数的加减乘除工具"""
    if op == "+":
        return "计算结果为{0}".format(a+b)

    elif op =="-":
        return "计算结果为{0}".format(a-b)
    
    elif op == "*":
        return "计算结果为{0}".format(a*b)

    elif op == "/":
        if b == 0:
            return "被除数不能为0"
        return "计算结果为: {}".format(a/b)

    else:
        return "计算器暂不支持该功能/功能异常" 




#加载env环境
load_dotenv()

#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2
)

#定义工具列表
tools_list = [calculte]

# 中间件实例化
hook_middleware = HookMiddleware()

#初始化agnet
agent = create_agent(
    model = llm_ai,
    tools = tools_list,
    middleware = [hook_middleware]
)

if __name__ == '__main__':
    user_input = "帮我计算123 * 456"
    print("用户提问：",user_input)

    response = agent.invoke({
        "messages":[
            {
                "role":"user",
                "content":user_input
            }
        ]
    })

    print("\n==========** 大模型最终输出 **===========\n")
    print(response)