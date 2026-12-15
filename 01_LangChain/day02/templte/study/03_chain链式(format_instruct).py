from langchain.chat_models import init_chat_model
from langchain_core.output_parsers import StrOutputParser,JsonOutputParser,PydanticOutputParser
from dotenv import load_dotenv
from pydantic import Field, BaseModel
import os
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

# 1.创建模型配置
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout=30,
    max_retries = 3,
)
#2.常见json数据结构
class AiResponse(BaseModel):
    ai_name : str = Field(description="AI助手名字") 
    type : str = Field(description="知识主题")
    style: str = Field(description="风格样式")
    content: str = Field(description="知识介绍内容")

# 3.创建Pydantic解释器
json_parser = PydanticOutputParser(pydantic_object=AiResponse)

# 4.创建提示词模板
template = ChatPromptTemplate.from_messages([
    ("system","你是计算机AI小助手,你的名字是{ai_name}。\n{format_instructions}"),
    ("user","我想了解{type}相关知识，请用{style}回答我")
])

# 5.绑定固定参数
template = template.partial(
    ai_name="小橘",
    format_instructions = json_parser.get_format_instructions()
)

# 6.链式调用创建
chain = template | llm_ai | json_parser

# 7.执行链式，传入动态业务参数
result = chain.invoke({
    "type":"langchian的format_instructions参数",
    "style":"简单易懂"
})

print(result.model_dump_json(indent=4))

