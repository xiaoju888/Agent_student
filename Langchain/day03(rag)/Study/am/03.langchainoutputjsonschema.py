from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from dotenv import load_dotenv
import os


load_dotenv()
user_json_schema={
    "title":"user_info",
    "type":"object",
    "properties":{
        "username":{"type":"string","description":"用户姓名"},
        "age":{"type":"integer","description":"用户年龄，整数"},
        "bobby":{"type":"string","description":"用户爱好"},
    },
    "required":["username","age"]
}

#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout=30,
    max_retries = 2,
    extra_body = {"thinking":{
        "type":"disabled"
    }}
)

#创建json解析器 ，复制吧json文本字符串转换为字典
json_parser = JsonOutputParser()

prompt = ChatPromptTemplate.from_messages([
    ("system","请严格输出json:schema:{schema}"),
    ("human","提取信息{text}")
])

chain = prompt | llm_ai

raw_msg = chain.invoke({
    "schema" : user_json_schema,
    "text"  :"提取信息：王五，28岁，爱好跳舞"
})

data=json_parser.invoke(raw_msg)
print(data)