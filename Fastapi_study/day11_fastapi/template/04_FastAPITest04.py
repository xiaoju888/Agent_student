"""
需求：做一个用户注册的post接口
1.使用pydantic定义注册请求模型，接收前端json请求体
2.校验规则：用户名长度2-16，年龄 18-60 手机号
3.使用响应模型，返回信息，不返回密码
4.增加业务异常，如果用户名 是admin 报错409 冲突 用户名已经存在
5.打开docs文档，在网页里测试

"""

#1.导入必要的库
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel,Field


#初始化fastapi应用实例
app = FastAPI(title="数据进出演示", version="1.0.0")

#2.定义请求模型
class UserRegister(BaseModel):
    username: str = Field(min_length=2,max_length=16,description="用户名：2-16位字符")
    password:str=Field(min_length=6,description="密码，最少6位！！！")
    age:int =Field(ge=18,le=60,description="年龄，必须18到60岁")
    phone:str=Field(description="手机号码")

#3.定义响应模型
class UserResponse(BaseModel):
    username:str
    age:int
    phone:str

#4.定义API路由接口
#@app.post 装饰器：
#1.注册一个http post方法的路由
# response_model=UserResponse 指定接口的响应模型
#作用：1.在API文档中展示返回数据结构
#作用：2.在运行的时候对返回数据进行序列化和过滤
@app.post("/register",response_model=UserResponse,summary="用户注册接口")
def register(user: UserRegister):
    #业务逻辑：检查用户名是否为 admin
    if user.username == "admin":
        raise HTTPException(status_code=409,detail="用户名admin已经被占用，请更换用户名！！！")
    #模拟数据持久化
    # db.session.add(user);db.session.commit()

    #返回结果：
    return user

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0",port=8000)