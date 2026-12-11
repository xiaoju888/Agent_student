#1.导入init_chat_model 统一模型初始化函数
from langchain.chat_models import init_chat_model
#2.导入消息类方法
from langchain_core.messages import SystemMessage,HumanMessage,AIMessage
import os
from dotenv import load_dotenv

load_dotenv()

#通过init_chat_model 初始化大模型：
llm = init_chat_model(
    model="deepseek-flash",
    # 使用openai兼容协议
    model_provider="openai",
    # 存入你的url地址
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    api_key=os.getenv("DEEPSEEK_API_KEY")
)

#哦古剑对话消息列表  列表中存放消息对象
messages=[
    #定义系统提示词 给ai设定角色
    SystemMessage(content="你是一个诗人"),
    #人类消息 用户的实际提问
    HumanMessage(content="写一首关于天气的诗")
]

#调用语言模型 进行推理生成
resp = llm.invoke(messages)
print(type(resp))
print(resp.content)