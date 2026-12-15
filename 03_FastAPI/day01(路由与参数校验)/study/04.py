# 1.导包
from fastapi import FastAPI, Path
from pydantic import BaseModel,Field


#初始化app
app = FastAPI(title = "请求体与响应体学习")


#定义请求体模型
class UserInfo(BaseModel):
    user_name : str = Field(min_length = 2, max_length=10, description = "用户名，长度2-10")
    password : str = Field(min_length=6,description="密码长度最少6位")
    age : int = Field(le=1, ge=60, descripiton="用户年龄")
    phone : str = Field(description="手机号")


#定义响应体
class user_Response(BaseModel):
    user_name : str 
    age : int 
    phone : str 


@app.post("/register", response_model = user_Response, summary = "用户注册接口")
def register(user: UserInfo):
    return user



