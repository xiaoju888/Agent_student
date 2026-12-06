#typeing制作python代码层面的类型提示，不做运行时数据校验
from typing import TypedDict
from langchain.chat_models import init_chat_model
import os
from dotenv import load_dotenv

load_dotenv()

#定义结构，做类型提示，无校验
class UserInfo(TypedDict):
    username : str
    age :  int
    hobby: str

#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout =30,
    max_retries = 2,
    #关闭思考模式
    extra_body={"thinking": {"type": "disabled"}},   # 关键

)

#使用with_structured_output 传入typedict 开始结构化输出
structured_model = llm_ai.with_structured_output(UserInfo)

#直接调用包装好的invoke 传入数据
result = structured_model.invoke(
    "请提取这个人的信息：张三，20岁，爱好打篮球"
)

print(type(result))
print(result)