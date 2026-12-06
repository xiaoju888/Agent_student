from langchain.chat_models import init_chat_model
from langchain_core.output_parsers import StrOutputParser,JsonOutputKeyToolsParser,PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
import os
import asyncio
from pydantic import Field,BaseModel

load_dotenv()

# 1.创建模型基础配置
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2,
)

# 2. 创建JSON数据结构类
class AiResponse(BaseModel):
    ai_model : str = Field(description = "AI助手的名字")
    type : str = Field(description="主题")
    style : str = Field(description="风格样式")
    content: str = Field(description="ai回答的内容")

# 3.创建Json解析器
json_parser = PydanticOutputParser(pydantic_object=AiResponse)

# 4.创建模型提示词模板
template = ChatPromptTemplate.from_messages([
    ("system", "你是计算机AI小助手，你的名字是{ai_name}。\n{format_instructions}"),
    ("human", "我想了解{type}相关知识，请用{style}回答我")]
)

# 5.绑定固定参数
template = template.partial(
    ai_name = "小橘",
    format_instructions = json_parser.get_format_instructions()
)

#6.创建链式调用
chain = template | llm_ai | json_parser


