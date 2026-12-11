#没有记忆
from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
import  os

from requests import api

load_dotenv()

model = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#定义第一轮消息：
messages=[
    {"role":"system","content":"你是一个非常棒的AI 助手！！！！"},
    {"role":"user","content":"你好，我叫小黄"}
]

resp1 = model.invoke(messages)
print(resp1.content)

messages2=[
    {"role":"user","content":"我叫什么名字？"}
]

resp2 = model.invoke(messages2)
print(resp2.content)

print("===============有了记忆之后====================")
messages3=[
    {"role":"system","content":"你是一个非常棒的AI助手！"},
    {"role":"user","content":"你好，我叫小张"}
]
resp3 = model.invoke(messages3)
print(resp3.content)

#添加记忆：append是列表追加方法
#把结果作为对应的角色 追加到 消息列表
messages3.append({"role":"assistant","content":resp3.content})

messages3.append({"role":"user","content":"我叫什么名字？"})

resp4 = model.invoke(messages3)
print(resp4.content)