# from fastapi import FastAPI, HTTPException, Depends, Header
# from pydantic import BaseModel, Field
# from typing import Optional, Union

# app = FastAPI(title="第二天fastapi的内容", version="1.0.0")


# #1.定义响应模型
# class UserResponse(BaseModel):
#     id : int
#     user_name : str

# #模拟数据库数据
# mock_db = [
#     {"id":1, "user_name":"zhangsan","password":"123"},
#     {"id":2, "user_name":"lisi", "password":"123"}
# ]

# #全局异常处理器
# @app.exception_handler(HTTPException)
# async def gloabl_http_excption_handler(requst, exc:HTTPException):
#     return {
#         "code" : exc.status_code,
#         "msg" : exc.detail,
#         "data" : None
#     }

# #查询用户接口
# @app.get("/user/{user_id}", response_model = UserResponse)
# async def get_user(user_id:int):
#     user = None
#     for item in mock_db:
#         if item["id"] == user_id:
#             user = item
#             break

#     if not user:
#         raise HTTPException(status_code=401, detail="用户不存在")
#     return user



# print("================================")
# 需求2：header 获取token+函数依赖+路由集依赖
# 我们做登录校验依赖
# 1.从请求头拿token
# 2.写一个依赖函数校验token，token合法拿当前用户ID,token为空或者错误抛出401
# 3.配置路由集依赖，这一组接口，全部自动校验token，不用每个接口都写一遍校验逻辑
# 4.新增接口，使用201状态码 演示自定义成功状态码


# 导包
from fastapi import FastAPI, HTTPException, Depends, Requests, APIRouter, Header
from typing import Optional,Union
from pydantic import BaseModel, Field
from fastapi.responses import JSONResponse


app = FastAPI(title="fastapi依赖注入")

#依旧定义全局的异常处理
@app.exception_handler(HTTPException)
async def global_exception_handler(requst: Requests, excption:HTTPException):
    #使用jsonresponse返回json
    return JSONResponse(
        status_code=excption.status_code,
        content={
            "msg":excption.detail
            "data" : None
        }
    )

#模拟数据库数据
mock_data = [
    {"id":1, "username":"zhangsan", "password":"123"},
    {"id":2, "username":"lisi", "password":"123"},
]

#校验token
def user_token_handler(authorization: Optional[str] = Header(default = None)):
    