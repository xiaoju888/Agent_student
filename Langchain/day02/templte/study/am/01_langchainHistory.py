from pathlib import Path

from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
import os

load_dotenv(override=True)

# 检查环境变量
print("API_KEY:", bool(os.getenv("DEEPSEEK_API_KEY")))
print("BASE_URL:", os.getenv("DEEPSEEK_BASE_URL"))


llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
)

# 2.定义消息列表
message = [
    {
        "role":"system","content":"你是一位ai小聚助手"
    },
    {
        "role":"user","content":"告诉我高等数学的学习路线"
    },
    {
        "role":"assistant", "content":"我刚才的提问的是啥"
    }
]
response = llm_ai.invoke(message)
print(response)