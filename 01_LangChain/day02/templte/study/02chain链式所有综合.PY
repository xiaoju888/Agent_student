from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
import os
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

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

# 2.定义JSON数据结构
class AIResponse(BaseModel):
    ai_name: str = Field(description="AI助手名称")
    type: str = Field(description="知识主题")
    style: str = Field(description="回答风格")
    content: str = Field(description="知识介绍内容")


# 3.创建Pydantic解析器
json_parser = PydanticOutputParser(pydantic_object=AIResponse)

# 4.创建提示词模板
template = ChatPromptTemplate.from_messages([
    ("system", "我是计算机AI小助手，我叫{ai_name}。\n{format_instructions}"),
    ("human", "我需要了解{type}相关知识，请用{style}回答我")
])

# 5.提前绑定固定参数
template = template.partial(
    ai_name="小橘",
    format_instructions=json_parser.get_format_instructions()
)

# 6.创建链式调用
chain = template | llm_ai | json_parser

# 7.执行链，传入动态业务参数
result = chain.invoke({
    "type": "agent",
    "style": "简单易懂"
})

print(result.model_dump_json(indent=4))