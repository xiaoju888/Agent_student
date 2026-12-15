
from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
import os
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser,JsonOutputParser 
from pydantic import BaseModel,Field


load_dotenv()


# 1.初始化大模型
llm_ai = init_chat_model(
    model="deepseek-flash",
    model_provider="openai",
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    timeout=30,
    max_retries=2,
)

# 2.创建提示词模板
template = ChatPromptTemplate.from_messages([
    ("system", "我是计算机AI小助手，我的名字是{ai_name}"),
    ("human", "我需要了解{type}相关知识，回答风格为{style}")
])

# 3.填充模板变量
messages = template.invoke({
    "ai_name": "小橘",
    "type": "高等数学",
    "style": "简单易懂"
})

# 4.调用大模型
response1 = llm_ai.invoke(messages)

# 5.1 StrOutputParser输出
print("5.1========StrOutputParser输出========")
## 创建其实例化
str_parser = StrOutputParser()
result = str_parser.invoke(response1)
print(result)
print(type(result))


# print("5.2========JsonOutputParser输出==========》")
# #创建其实例化
# json_parser = JsonOutputParser()
# result2 = json_parser.invoke(response1)
# print(result2)
# print(type(result2))









