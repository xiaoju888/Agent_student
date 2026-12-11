#1.导包
from langchain_core.output_parsers import  StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model

#1.初始化大模型对象
ollama_llm = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")

#2.构建聊天提示词模版对象
prompt = ChatPromptTemplate.from_messages([("system", "你是一个简短回答助手"), ("human", "{data}")])

#3.实例化字符串输出解析器对象
parser = StrOutputParser()

#使用| 运算符 构建langchain链chain 执行流水线串联
chain= prompt | ollama_llm | parser

#执行invoke
result = chain.invoke({"data": "介绍一下什么是输出解析器"})

print("返回的数据类型：",type(result))
print(result)