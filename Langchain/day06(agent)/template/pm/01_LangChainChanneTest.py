import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain.chat_models import init_chat_model
from typing import Any


#1.自定义中间件 日志中间件
class LogMiddleware(AgentMiddleware):
    def before_model(self,state:dict[str, Any],runtime) :
        print("===========中间件 before_model 触发 准备调用大模型=========")
        print("当前对话消息：",state["messages"])
        return None
    #钩子函数：大模型返回结果之后，进入下一步前触发
    def after_model(self,state:dict[str, Any],runtime):
        print("============中间件  alter_model 触发 大模型樊麾结果=======")
        last_msg = state["messages"][-1]
        print("模型输出的内容：",last_msg.content)
        return None
    #定义函数：统一美化控制台报错
def print_error(title :str,err:Exception) -> None:
    #定义字典 key是异常的类名字符串 value是对应的排错提示
    hints={
        "KeyError":"取的字段不存在，先print出原始字典 看看里面有哪些key",
        "TypeError":"调用参数不对，对照被调用函数的签名检查参数名",
        "NotFoundError":"模型名或者接口路径不存在 确定model与base_url是否匹配",
        "APIConnectionError":"网络不同或者地址写错，检查.env的base_url",
        "AuthenticationError":"API KEY不对 检查 .env的API Key"
    }
    print("="*100)
    print(f"执行出错：{title}")
    print(f"错误类型：{type(err).__name__}")
    print(f"错误详情：{err}")
    hint = hints.get(type(err).__name__)
    if hint:
        print(f"排查提示：{hint}")
    print("="*100)

#定义初始化基础组件
load_dotenv(verbose=True)
llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))


#创建agent 挂在中间件
agent = create_agent(model=llm, tools=[], middleware=[LogMiddleware()])

# 执行agent
print("==========开始调用agent执行 传入用户消息==============")
try:
    result = agent.invoke({"messages": [{"role": "user", "content": "解释一下什么是大语言模型？"}]})
except Exception as e:
    print_error("调用agent失败，",e)
    raise SystemExit(1) from None
print("========打印最终的结果：")
print(result["messages"][-1].content)