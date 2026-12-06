from langchain.chat_models import init_chat_model
from  langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser


#1.手写jsonschema 定义我们想要提取的数据长什么样子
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

#对接大模型
model = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")


#创建json解析器对象 负责把json文本字符串 转换为字典
parser = JsonOutputParser()

prompt = ChatPromptTemplate.from_messages(
    [("system", "请严格输出json：schema：{schema}"), ("human", "提取信息：{text}")])

chain=prompt | model

raw_msg = chain.invoke({"schema": user_json_schema, "text": "提取信息：王五，28岁，爱好跳舞"})

print(raw_msg)
parsed_data = parser.invoke(raw_msg)
print(parsed_data)

print("姓名：",parsed_data["username"])