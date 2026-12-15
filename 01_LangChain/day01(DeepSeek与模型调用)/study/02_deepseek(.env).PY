from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import os
import httpx
import sys
from pathlib import Path


# 加载环境变量
project_path = Path(__file__).resolve().parent.parent
load_dotenv(project_path / ".api_key_evn" / ".env")

llm_ai = ChatOpenAI(
    model = "deepseek-flash",
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    temperature = 0.6,
    timeout = 30,
    max_retries = 1,
    # 自定义一个http客户端 verify=False 关闭证书校验 仅本地调试用
    http_client = httpx.Client(verify=False)
)
print("===============1.文本提示 直接传字符串 单次 一问一答")
resp1 = llm_ai.invoke("鞠躬尽瘁，死而后已的意思是什么？")
print(resp1.content)

print("===========2、消息对消列表：=========")
msg_list = [
    SystemMessage(content="你是计算机岗位助手，回答简短通俗易懂" ),
    HumanMessage(content="解释一下ai应用开发的工作内容")
]

resp2 = llm_ai.invoke(msg_list)
print(resp2.content)

print("==========ai的第二轮回话========")
msg_list2 = [
    SystemMessage(content="你是记忆助手，回答简短通俗易懂"),
    HumanMessage(content="上一段对话叙述的什么"),
]

msg_list2.append(resp2)
response3 = llm_ai.invoke(msg_list2)
print(response3.content)