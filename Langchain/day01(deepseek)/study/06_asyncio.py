import asyncio
from pathlib import Path
import time
import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage,HumanMessage
import httpx
from dotenv import load_dotenv

# 加载当前目录下的环境变量文件
env_path = Path(__file__).resolve().parent / ".api_key_evn" / ".env"
load_dotenv(env_path, override=True)

llm_ai = ChatOpenAI(
    model = "deepseek-flash",
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    timeout=30,
    max_retries=2,
)
#异步函数
async def asyncio_llm():
    print("========异步 await调用执行开始======")
    start_time = time.time()
    response1 = await llm_ai.ainvoke(
        [HumanMessage(content="解释一下异步爬虫")]
    ) 
    print("输出器异步调用结果{}".fromat(response1))
    end_time = time.time()
    print("异步调用ainvoke耗时:{}".format(end_time-start_time))

asyncio.run(asyncio_llm)
