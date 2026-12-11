from pathlib import Path
import time
from dotenv import load_dotenv
import os
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage,SystemMessage
import httpx



# 加载当前目录下的环境变量文件
env_path = Path(__file__).resolve().parent / ".api_key_evn" / ".env"
load_dotenv(env_path, override=True)

# 检查环境变量
print("API_KEY:", bool(os.getenv("DEEPSEEK_API_KEY")))
print("BASE_URL:", os.getenv("DEEPSEEK_BASE_URL"))

llm_ai = ChatOpenAI(
    model = "deepseek-chat",
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    timeout = 30,
    max_retries = 1
)

print("==========同步显示串行执行=========")
start_time = time.time()

query_list = [
    [HumanMessage(content="讲一个小故事")],
    [HumanMessage(content="说明一下同步与异步的区别")],
    [HumanMessage(content="讲一下当前的ai应用开发工程师的就业环境")]
]

#通过循环 做同步串行的执行
for index,msg in enumerate(query_list):
    response = llm_ai.invoke(msg)
    print("任务{}返回的结果为:".format(index+1))
    print("{}".format(response.content))
    print("===============>>>>>>>")

end_time = time.time()
print("\n同步执行花费的总耗时为P{}".format(end_time-start_time))