from langchain.chat_models import init_chat_model
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
import asyncio
import os

load_dotenv()

# 1.初始化模型
llm_ai = init_chat_model(
    model="deepseek-flash",
    model_provider="openai",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    timeout=30,
    max_retries=2,
)

# 2.创建提示词模板
template = ChatPromptTemplate.from_messages([
    ("system", "你是Python开发助手，请简单易懂地回答问题"),
    ("human", "介绍{type}的概念，控制在100字以内")
])

# 3.创建执行链
chain = template | llm_ai | StrOutputParser()


# 4.同步调用
def test_invoke():
    result = chain.invoke({"type": "装饰器"})
    print(result)


# 5.异步调用
async def test_ainvoke():
    result = await chain.ainvoke({"type": "生成器"})
    print(result)


# 6.同步流式
def test_stream():
    for chunk in chain.stream({"type": "迭代器"}):
        print(chunk, end="", flush=True)
    print()


# 7.异步流式
async def test_astream():
    async for chunk in chain.astream({"type": "闭包"}):
        print(chunk, end="", flush=True)
    print()


# 8.批量调用
def test_batch():
    data = [
        {"type": "多线程"},
        {"type": "多进程"},
        {"type": "异步"}
    ]

    results = chain.batch(
        data,
        config={"max_concurrency": 2}
    )

    for result in results:
        print(result)


# 9.异步批量
async def test_abatch():
    data = [
        {"type": "装饰器"},
        {"type": "生成器"},
        {"type": "迭代器"}
    ]

    results = await chain.abatch(
        data,
        config={"max_concurrency": 2}
    )

    for result in results:
        print(result)


# 10.主程序
if __name__ == "__main__":

    print("同步调用")
    test_invoke()

    print("异步调用")
    asyncio.run(test_ainvoke())

    print("同步流式")
    test_stream()

    print("异步流式")
    asyncio.run(test_astream())

    print("批量调用")
    test_batch()

    print("异步批量")
    asyncio.run(test_abatch())