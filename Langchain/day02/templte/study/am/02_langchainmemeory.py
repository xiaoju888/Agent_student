from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
import os

load_dotenv()

llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL")
)

print("==========1.没有存储记忆的两轮对话============")

# 第一轮对话
messages = [
    {"role":"system","content":"你是小聚ai助手"},
    {"role":"user","content":"我是小黄你好"}
]

response1 = llm_ai.invoke(messages)
print("第一轮：",response1.content)

# 第二轮对话，没有传入历史消息
messages2 = [
    {"role":"user","content":"我是用户，我叫什么名字"}
]

response2 = llm_ai.invoke(messages2)
print("第二轮：",response2.content)


print("==========2.有存储记忆的两轮对话============")

# 复制第一轮的历史消息
messages3 = messages.copy()

# 保存第一轮AI回答
messages3.append({"role":"assistant","content":response1.content})

# 添加第二轮用户问题
messages3.append({"role":"user","content":"我是用户，我姓什么"})

# 传入完整历史消息
response3 = llm_ai.invoke(messages3)
print("第二轮：",response3.content)

# 保存第二轮AI回答
messages3.append({"role":"assistant","content":response3.content})

# 添加第三轮用户问题
messages3.append({"role":"user","content":"我刚才叫什么名字？"})

response4 = llm_ai.invoke(messages3)
print("第三轮：",response4.content)

print("历史消息：",messages3)