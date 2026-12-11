from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
import os

from openai import base_url

#1.读取环境配置
load_dotenv(override=True)

model = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#2.定义小学列表
messages=[
    {"role":"system","content":"你是一个专业的数学老师"},
    {"role":"user","content":"2+3*2=?"},
    {"role":"assistant","content":"8"},
    {"role":"user","content":"我刚才提问了什么问题？"}
]

response = model.invoke(messages)
print(response.content)