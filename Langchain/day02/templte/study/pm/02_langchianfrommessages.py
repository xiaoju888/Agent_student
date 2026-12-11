from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os

load_dotenv()
llm = ChatOpenAI(
    model = "deepseek-flash",
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    timeout=30,
    max_retries = 2,
)

prompt = ChatPromptTemplate.from_messages([
   ("system", "你是一名专业的 {language} 开发专家。"),
   ("human", "请解释 {topic} 的概念，并给出代码示例。"),
])
# 填充变量
messages = prompt.invoke({
  "language": "Python",
  "topic": "装饰器",
})

response = llm.invoke(messages)
print(response.content)
