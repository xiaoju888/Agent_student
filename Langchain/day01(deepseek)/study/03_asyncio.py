import asyncio
import os 
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage,HumanMessage
from langchain_openai import ChatOpenAI
import httpx

load_dotenv()

llm_ai = ChatOpenAI(
    model = "deepseek-flash",
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    temperature = 0.5,
    timeout = 30,
    max_retries = 1,
    http_client = httpx.Client(verify=False)
)

print("============1.w对话式回答==========")
ai_msg = [
    SystemMessage(content="你是一个计算机岗位助手，回答简短通俗易懂"),
    HumanMessage(content="解释一下ai应用开发的工作内容")
]

response_msg = llm_ai.invoke(ai_msg)
print(response_msg.content)

print("=============2. 同步stream 流式输出================")
stream_msg = [
    SystemMessage(content = "你是一个boos面试官，回答简短通俗易懂"),
    HumanMessage(content = "请你模拟面试，几个常见的问题来提问我")
]
response_msg2 = llm_ai.stream(stream_msg)
for chunk in response_msg2:
    #flush=true 强制刷新缓存区，立刻打印，不缓存
    print(chunk.content,end="!@",flush=True)



