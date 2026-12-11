import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain.chat_models import init_chat_model
from typing import Any


#自定义中间件 --- 日志中间件
class LogMiddleware(AgentMiddleware):
    def before_model(self,state:dict[str,Any],runtime):
        print("=========中间件 befor_model 触发，准备调用大模型====")
        print("当前对话为{}".format(state["messages"]))

    #钩子函数： 大模型返回结果之后，进入下一步触发
    def after_model(self,state:dict[str,Any],runtime):
        print("=========中间键 after_model, 大模型调用后的结果=====")
        last_msg = state["messages"][-1]
        print("大模型输出的内容{}".format(last_msg.content))


#加载env环境
load_dotenv()

#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2,
)

#创建anget 挂载中间件
agent = create_agent(
    model = llm_ai,
    tools = [],
    middleware = [LogMiddleware()]
)


#执行agent
print("===========开始调用agent执行 传入用户的信息===========")

response = agent.invoke({
    "messages":[{
        "role":"user",
        "content":"解释一下什么是agent的中间件，简单易懂的方式回答，以及和触发器有什么区别"
    }]
    })

print(response)