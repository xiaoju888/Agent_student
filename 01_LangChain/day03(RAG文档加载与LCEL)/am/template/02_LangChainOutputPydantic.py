from langchain.chat_models import init_chat_model
import os
from dotenv import load_dotenv
from pydantic import Field, BaseModel

class Address(BaseModel):
    province: str =Field(description="所在省份")
    city:str = Field(description="所在城市")

class UserInfo(BaseModel):
    username: str =Field(description="用户姓名")
    age:int=Field(description="用户年龄，必须是整数数字")
    hobby:str=Field(description="用户爱好")
    address: Address

#初始化大模型对象
model = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2,
    # extra_body = {"thinkings":{"type":"disabled"}}
)

structured_model = model.with_structured_output(UserInfo)

text="""
用户信息：张无忌，25岁，爱好唱歌，家住在河南省郑州市
用户信息：张老三，28岁，爱好游泳，家住在河南省洛阳市
"""

result = structured_model.invoke(text)

print(type(result))
# 获取里面的数据
print(result.username)
print(result)



