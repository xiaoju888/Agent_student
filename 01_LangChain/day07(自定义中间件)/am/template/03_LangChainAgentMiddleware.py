import os
from dotenv import load_dotenv
from langchain.agents import create_agent, AgentState
from langchain.agents.middleware import AgentMiddleware
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from typing import NotRequired
import time

#1.自定义状态结构
class TimeStatState(AgentState):
    start_time:NotRequired[float]

#自定义中间件类 统计每次调用大模型的耗时
class TimeStaMiddleware(AgentMiddleware):
    state_schema = TimeStatState

    def before_model(self,state: TimeStatState,runtime):
        print("============自定义中间件 before_model 准备调用大模型=======")
        # state["start_time"] = time.time()
        return {"start_time":time.time()}

    def after_model(self,state: TimeStatState,runtime):
        start = state.get("start_time")
        if start is not None:
            cost = time.time() - start
            print(f"==============自定义中间件：alter_model 模型调用耗时：{cost:.2f} 秒")
        return None

@tool
def get_weather(city:str)->str:
    """查询城市天气"""
    return f"{city} 今天天气晴朗，25度"


load_dotenv()

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

time_middleware = TimeStaMiddleware()

agent = create_agent(model=llm, tools=[get_weather], middleware=[time_middleware])

if __name__ == '__main__':

    text="帮我查询郑州天气"
    print("用户提问：",text)

    res = agent.invoke({"messages": [{"role": "user", "content": "帮我查询郑州天气"}]})

    print("\n agent最终回答：",res["messages"][-1].content)