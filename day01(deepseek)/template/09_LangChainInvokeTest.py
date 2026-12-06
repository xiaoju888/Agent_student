import time

from dotenv import load_dotenv
import os
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage,HumanMessage,AIMessage


load_dotenv()

llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"))


print("===同步演示  串行 执行")
start_time = time.time()

query_list=[
    [HumanMessage("将一个小故事")],
    [HumanMessage("解释一下什么是同步")],
    [HumanMessage("写一句风景文案")]
]


#通过for循环 做同步串行执行
for msg in query_list:
    try:
        res = llm.invoke(msg)
        print("\n", res.content)
    except Exception as e:
        print("\n 任务调用失败❌️ 异常信息：", e)

end_time=time.time()
print("同步总耗时：", end_time-start_time)