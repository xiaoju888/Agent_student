#异步编程库
import asyncio
from dotenv import load_dotenv
import os
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage,HumanMessage,AIMessage

load_dotenv()

llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))


print("==============1.invoke")
resp_invoke = llm.invoke([HumanMessage(content="介绍一下langchain")])
print(resp_invoke.content)

print("=============2.同步 stream 流式输出")
stream_msg = llm.stream([HumanMessage(content="用简短的几句话介绍一下agent智能体")])
#for循环 遍历我的迭代器 每一次循环 拿到一小块的分片数据
for chunk in stream_msg:
    #end取消自动换行
    #flush=true 强制刷新缓冲区，立刻打印 不缓存
    print(chunk.content,end="",flush=True)
print("\n\n")