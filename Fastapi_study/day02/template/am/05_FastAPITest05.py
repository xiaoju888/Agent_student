from fastapi import FastAPI,HTTPException,Depends,Header
from pydantic import BaseModel
from typing import Optional,Union

app = FastAPI(title="这是第二天的FastAPI的内容",version="1.0.0")


#需求：
"""
做一个根据ID查询用户的接口
1.数据库原始用户有密码，响应模型自动隐藏密码
2.用户不存在主动抛出404
3.全局捕获异常，统一返回格式/code/msg/data
4.查询成功返回200
"""

#1.定义响应模型，控制返回哪些字段，自动过滤敏感信息
class UserResp(BaseModel):
    id:int
    username:str

#模拟数据库数据
mock_db=[
    {"id":1,"username":"zhangsan","password":"123456"},
    {"id":2,"username":"lisi","password":"654321"},
]

#2.q全局异常处理器，同意格式返回http异常的返回格式
#定义异步异常处理函数，固定两个形参 1.本次请求对象 2 捕获到的异常实例
@app.exception_handler(HTTPException)
async def global_http_exception_handler(request,exc:HTTPException):
    #自定义统一返回JSON结构
    return {
        "code":exc.status_code,
        "msg:":exc.detail,
        "data":None
    }
#3.查询用户接口 使用response_model 自动过滤返回的字段
@app.get("/user/{user_id}",response_model=UserResp)
def get_user(user_id :int):
    user=None
    for item in mock_db:
        if item["id"] == user_id:
            user=item
            break
    if not user:
        raise HTTPException(status_code=404,detail="用户不存在！！！")
    return user

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8000)


# 需求2：header 获取token+函数依赖+路由集依赖
# 我们做登录校验依赖
# 1.从请求头拿token
# 2.写一个依赖函数校验token，token合法拿当前用户ID,token为空或者错误抛出401
# 3.配置路由集依赖，这一组接口，全部自动校验token，不用每个接口都写一遍校验逻辑
# 4.新增接口，使用201状态码 演示自定义成功状态码

from fastapi import FastAPI,HTTPException,Depends,Header,Request
from pydantic import BaseModel
from fastapi.responses import JSONResponse
from fastapi import APIRouter
from typing import Optional

app = FastAPI(title="进阶案例")

#定义全局异常唇部护理仪，使用jsonresponse 保证统一返回格式生效
@app.exception_handler(HTTPException)
async def global_http_exception_handler(request: Request,exc: HTTPException) :
    #使用jsonresponse构造返回
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code":exc.status_code,
            "msg":exc.detail,
            "data":None
        }
    )
#模拟数据
mock_db=[
    {"id":1,"username":"zhangsan","password":"123456"},
    {"id":2,"username":"lisi","password":"654321"},
]

#header 获取token +函数依赖+路由级依赖
valid_token="abc123zs"


#函数依赖 ：校验token 抽取公共鉴权逻辑
def get_current_user(authorization:Optional[str]=Header(default=None)):
    if authorization is None:
        raise HTTPException(status_code=401,detail="缺少请求头，请携带token！！！！")
    #提出beafer前缀，前端一般转 Bearer xxx
    token = authorization.replace("Bearer ", "")
    #做合法的token对比
    if token != valid_token:
        raise HTTPException(status_code=401,detail="token无效，鉴权失败！！！！")
    return {"uid":1001,"username":"admin"}
# 请求体模型、
class UserCreate(BaseModel):
    username: str
#创建用户分组子路由
user_router = APIRouter(prefix="/api/user", dependencies=[Depends(get_current_user)])


#新增用户接口：post请求
@user_router.post("/add",status_code=201)
def add_user(user_info:UserCreate):
    return {
        "msg":"用户创建成功！！！",
        "data":user_info
    }

app.include_router(user_router)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8000)


# """
# curl -X POST "http://127.0.0.1:8000/api/user/add " \
# -H "Authorization: Bearer abc123zs" \
# -H "Content-Type: application/json" \
# -d '{"username": "zhangsan"}'

# curl -X POST "http://127.0.0.1:8000/api/user/add" ^
# -H "Authorization: Bearer helloword" ^
# -H "Content-Type: application/json" ^
# -d "{\"username\": \"zhangsan\"}"
# """