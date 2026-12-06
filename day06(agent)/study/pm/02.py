import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain.chat_models import init_chat_model
from langchain.tools import tool
#使用内存版的检查点进行回话存储，作用是同一个threaad_id下的多次的invoke调用可以共享
from langgraph.checkpoint.memory import InMemorySaver

#使用tool装饰器， 定义一个加法工具 ， 用agent工具调用这个工具的能力

@tool
def add(a:float, b:float)->float:
    "计算两个数相加的和"
    return a+b

#初始化env环境
load_dotenv()

#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2,
)

#创建摘要中间件
summerizationmiddleware = SummarizationMiddleware(
    model = llm_ai,
    #压缩触发条件，必须是元祖
    trigger = ("tokens",300),
    #压缩后保留的信息
    keep = ("messages",3)
)


#初始化agent配置
agent = create_agent(
    model = llm_ai,
    tools = [add],
    middleware = [summerizationmiddleware],
    checkpointer = InMemorySaver()
)

#定义回话配置
config = {
    "configurable":{
        "thread_id":"demo001"
    }
}

#定义表辅助函数 用来打印会话状态 观察摘要中间件有没有生效
def show_history(tag:str,resp:dict)->None:
    msgs = resp["messages"]
    #定义判断逻辑 摘要消息带固定文本标记
    compressd = any("Here is a summary of the conversation to date" in str(m.content) for m in msgs)
    #打印标记：
    print(f"{tag} 当前历史共：{len(msgs)} 条消息 是否已经触发摘要压缩：{compressd}")


#开启独轮对话
response = agent.invoke(
    {"messages":[
        {
            "role":"user",
            "content":"我想了解一下中间件"
        }
    ]},
    config = config
)

#取出消息列表的最后一条，就是大模型的返回的回答
print("第一轮对话回答{}".format(response["messages"][-1].content))

show_history("第一轮：", response)

#第二轮对话，继续传入同一个config
response2 = agent.invoke(
    {
        "messages":[
            {
                "role":"user",
                "content":"langchain的学习路线是怎么样的，什么时候去学langchain的中间件"
            }
        ]
    },
    config = config
)
print("第2轮回答======>>>>>{}".format(response2["messages"][-1]))
show_history("第2轮：", response2)

#第三轮会话测试
response3 = agent.invoke(
    {"messages":[
        {
            "role":"user",
            "content":"帮我计算1+2+3+4+5"
        }
    ]},
    config = config
)

print("第三轮回答======>>>>>{}".format(response["messages"][-1]))
show_history("第三轮：", response3)
