import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
#内存版的检查点存储， 也就是会话存储器 作用：同一个thread_id下多次invoke调用可以共享 累计历史对话
from langgraph.checkpoint.memory import InMemorySaver


#1.使用tool装饰器 定义一个加法工具 用来演示agent工具的调用能力
@tool
def add(a:int,b:int) -> int:
    """计算两个数字相加"""
    return a+b

#初始化基础组件
load_dotenv()

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#创建摘要中间件
summarization_middleware = SummarizationMiddleware(
    model=llm,
    # 压缩触发条件 必须是元组
    trigger=("tokens", 300),
    # 压缩后保留的消息
    keep=("messages", 4)
)
#创建agent 挂载摘要中间件
agent = create_agent(model=llm, tools=[add], middleware=[summarization_middleware], checkpointer=InMemorySaver())


#定义会话配置
config={"configurable":{"thread_id":"demo001"}}


#定义表辅助函数 用来打印会话状态 观察摘要中间件有没有生效
def show_history(tag:str,resp:dict)->None:
    msgs = resp["messages"]
    #定义判断逻辑 摘要消息带固定文本标记
    compressd = any("Here is a summary of the conversation to date" in str(m.content) for m in msgs)
    #打印标记：
    print(f"{tag} 当前历史共：{len(msgs)} 条消息 是否已经触发摘要压缩：{compressd}")

#开启渡轮对话：
resp1 = agent.invoke(
    {"messages": [{"role": "user", "content": "你好，我想了解python基础，我今年22岁，平时上班做数据处理，想学习AI开发"}]},
    config=config)


#驱虎消息列表最后一条 就是大模型返回的回答
print("第一轮回答：",resp1["messages"][-1].content)

show_history("第一轮：",resp1)

#第二轮对话 继续传入同一个config
resp2 = agent.invoke(
    {"messages": [{"role": "user", "content": "我想学习langChain 先学会agenthe中间件，之后做一个回答机器人"}]},
    config=config)
print("第二轮回答：",resp2["messages"][-1].content)
show_history("第二轮：",resp2)

resp3 = agent.invoke(
    {"messages": [{"role": "user", "content": "帮我算123+456"}]},
    config=config)

print("第三轮回答：",resp3["messages"][-1].content)
show_history("第三轮：",resp3)