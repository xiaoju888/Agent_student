from langchain.chat_models import init_chat_model
from langchain_core.output_parsers import StrOutputParser, PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import asyncio
import os

load_dotenv()

# 1.初始化大模型
llm_ai = init_chat_model(
    model="deepseek-flash",
    model_provider="openai",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    timeout=30,
    max_retries=2,
)

# 2.定义JSON数据结构
class AiResponse(BaseModel):
    ai_name: str = Field(description="AI助手名字")
    type: str = Field(description="知识主题")
    style: str = Field(description="回答风格")
    content: str = Field(description="知识介绍内容")


# 3.创建解析器
json_parser = PydanticOutputParser(pydantic_object=AiResponse)

# 4.创建提示词模板
template = ChatPromptTemplate.from_messages([
    ("system", "你是计算机AI小助手，你的名字是{ai_name}。\n{format_instructions}"),
    ("human", "我想了解{type}相关知识，请用{style}回答我")
])

# 5.绑定固定参数
template = template.partial(
    ai_name="小橘",
    format_instructions=json_parser.get_format_instructions()
)

# 6.创建链式调用
chain = template | llm_ai | json_parser


# 7.同步调用
def test_invoke():
    result = chain.invoke({
        "type": "Python装饰器",
        "style": "简单易懂"
    })

    print(result.model_dump_json(indent=4))


# 8.异步调用
async def test_ainvoke():
    result = await chain.ainvoke({
        "type": "Python生成器",
        "style": "简单易懂"
    })

    print(result.model_dump_json(indent=4))


# 9.批量调用
def test_batch():
    data = [
        {"type": "Python装饰器", "style": "简单易懂"},
        {"type": "Python生成器", "style": "简单易懂"},
        {"type": "Python迭代器", "style": "简单易懂"}
    ]

    results = chain.batch(
        data,
        config={"max_concurrency": 2}
    )

    for result in results:
        print(result.model_dump_json(indent=4))


# 10.异步批量
async def test_abatch():
    data = [
        {"type": "Python多线程", "style": "简单易懂"},
        {"type": "Python多进程", "style": "简单易懂"},
        {"type": "Python异步", "style": "简单易懂"}
    ]

    results = await chain.abatch(
        data,
        config={"max_concurrency": 2}
    )

    for result in results:
        print(result.model_dump_json(indent=4))


# 11.流式输出
def test_stream():
    for chunk in chain.stream({
        "type": "LangChain",
        "style": "简单易懂"
    }):
        print(chunk)


# 12.异步流式
async def test_astream():
    async for chunk in chain.astream({
        "type": "LangChain Agent",
        "style": "简单易懂"
    }):
        print(chunk)


# 13.主程序
if __name__ == "__main__":

    test_invoke()

    # asyncio.run(test_ainvoke())

    # test_batch()

    # asyncio.run(test_abatch())

    # test_stream()

    # asyncio.run(test_astream())