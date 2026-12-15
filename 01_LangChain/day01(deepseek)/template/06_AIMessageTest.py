import os
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage,HumanMessage,AIMessage
from langchain_openai import ChatOpenAI
#http请求库 自定义http客户端 关闭ssl整数校验 用于本地调试应急
import httpx

load_dotenv()

chat = ChatOpenAI(
    model="deepseek-flash",
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    temperature=0.7,
    timeout=60,
    max_retries=2,
    # 自定义一个http客户端 verify=False 关闭证书校验 仅本地调试用
    http_client=httpx.Client(verify=False)
)


print("===================1.文本提示 直接传字符串 单次 一问一答")
resp1 = chat.invoke("说一下小明为什么叫小明")
print(resp1.content)

print("===============2.消息对象列表、消息提示")
msg_list=[
    SystemMessage(content="你是一个名小学老师，回答简短易懂========="),
    HumanMessage(content="解释一下什么是月亮？")
]

resp2 = chat.invoke(msg_list)
print(f"AI回答：{resp2.content}")

#我想实现多伦对话：
msg_list.append(resp2)
msg_list.append(HumanMessage(content="月亮会发光吗？"))

resp3 = chat.invoke(msg_list)
print("AI第二轮回答：",resp3.content)


print("================3.字典格式：原生openai字典列表")
dict_msg=[
    {"role":"system","content":"你是幽默的科普博主"},
    {"role":"user","content":"为什么天空是蓝色的？"}
]

resp4 = chat.invoke(dict_msg)
print(resp4.content)

print("rep2消息类型：",type(resp2))