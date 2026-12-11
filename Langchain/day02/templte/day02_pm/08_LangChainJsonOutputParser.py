from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel,Field
from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model

#1.使用工具定义我们想要的数据结构 定义好字段 类型
class NewsInfo(BaseModel):
    #title 字段 字符串类型 file的description告诉大模型 这个字段 代表新闻标题
    title:str=Field(description="新闻的标题")
    publish_time: str =Field(description="新闻发布时间")
    brief: str =Field(description="新闻简短摘要")

ollama_llm = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")

#实例化json解析器 传入我们定义好的内容
parser = JsonOutputParser(pydantic_object=NewsInfo)

#通过get_format_instaructions 自动生成一大段公式约束提示文本
format_instr = parser.get_format_instructions()

#构建聊天提示词模版对象
prompt = ChatPromptTemplate.from_messages(
    [("system", "你是新闻解析注释，请按照要求输出：{format_instrs}"), ("human", "请解析下面这段新闻内容：{news_text}")])

#使用光耦 构建 处理链
chain= prompt | ollama_llm | parser

result = chain.invoke(
    {"format_instrs": format_instr, "news_text": "2026年10月10号，人工智能技术快速发展，大模型应用开发越来越普及。。。。"})
print(type(result))
print(result)