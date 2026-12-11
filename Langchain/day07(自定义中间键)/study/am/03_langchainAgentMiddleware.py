from langchain.chat_models import init_chat_model
from langchain.agents import create_agent, AgentState
from langchain_core.tools import tool
from langchain.agents.middleware import AgentMiddleware
from dotenv import load_dotenv
from typing import NotRequired
import os
import time

# 自定义状态结构
class TimeState(AgentState):
    start_time: NotRequired[float]

#自定义中间件类，统计每次调用大模型的耗时、
class TimeStateMiddleware(AgentMiddleware):
    state_schema = TimeState

    def before_model(self, state:TimeState, runtime):
        print("==================自定义中间件 before_model 开始准备调用大模型================")
        return {"start_time": time.time()} 

    def after_model(self, state:TimeState, runtime):
        print("==============自定义中间件 after_model 调用大模型结束")
        start_time = state.get("statrt_time")
        if start_time is not None:
            end_time = time.time()
            cost = end_time-start_time
            print("------->>>>>调用耗时为：{}".format(cost))

@tool
def get_weather(city:str)->str:
    """获取城市天气"""
    return "城市：{0},今日天气多云，25℃".format(city)


# 加载env环境
load_dotenv()

#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2
)

middleware_list = [TimeStateMiddleware()]
#创建agnet
agent = create_agent(
    model = llm_ai,
    tools = [get_weather],
    middleware=middleware_list,
)


if __name__ == '__main__':

    text="帮我查询郑州天气"
    print("用户提问：",text)

    res = agent.invoke({"messages": [{"role": "user", "content": "帮我查询郑州天气"}]})

    print("\n agent最终回答：",res["messages"][-1].content)