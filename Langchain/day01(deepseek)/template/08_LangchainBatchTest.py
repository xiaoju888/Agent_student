from dotenv import load_dotenv
import os
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage,HumanMessage,AIMessage
from langchain_openai import ChatOpenAI
from openai import base_url
import httpx

load_dotenv()

chat = ChatOpenAI(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"), api_key=os.getenv("DEEPSEEK_API_KEY"),
                temperature=0.6, timeout=30, max_retries=1, http_client=httpx.Client(verify=False))


print("=================== batch 批量调用==================")
task_list=[
    #任务一 成语解释
    [
        SystemMessage(content="你是语文老师，回答简短"),
        HumanMessage(content="解释成语：闻鸡起舞")
    ],
    #任务二：写短句
    [
        SystemMessage(content="输出一句简短文案"),
        HumanMessage(content="写一句冬日风景短剧")
    ],
    [
        SystemMessage(content="直接说出答案"),
        HumanMessage(content="125乘以8等于多少")
    ],
    [
        SystemMessage(content="通俗简短回答"),
        HumanMessage(content="为什么会下雪？")
    ]
]

batch_result = chat.batch(task_list)

#循环遍历 批量返回结果
for inx,result in enumerate(batch_result):
    print(f"任务：{inx+1} 输出")
    print(result.content)
    print("="*200)

#如果我有4个任务，其中1个任务 网络超时报错 会发生什么？
#整个batch调用直接抛出异常 全部失败
#工作中：如果需要容错，建议循环逐个invoke 自己捕获异常 避免一个任务失败会全部挂掉

#batch里面的各个任务之间 会互相打扰上下文吗？
#不会，每个任务都是独立的消息列表 完全隔离