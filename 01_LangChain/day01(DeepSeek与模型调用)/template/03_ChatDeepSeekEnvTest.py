from langchain_deepseek import ChatDeepSeek
from dotenv import load_dotenv

load_dotenv(override=True)

llm = ChatDeepSeek(model="deepseek-flash")


print(llm.invoke("讲讲河南这个城市"))