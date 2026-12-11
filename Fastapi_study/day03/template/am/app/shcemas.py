#请求响应校验
from pydantic import BaseModel, ConfigDict

#请求模型：创建用户时前端传的参数
class UserCreate(BaseModel):
    username: str
    phone:str
    password: str

#定义响应模型：
class UserResponse(BaseModel):
    #Pydantic v2 用 from_attributes 读取 ORM 对象属性
    model_config = ConfigDict(from_attributes=True)

    id:int
    username: str
    phone: str