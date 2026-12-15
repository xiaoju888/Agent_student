import logging
from fastapi import FastAPI,Request,HTTPException
from pydantic import BaseModel
import time


#1.配置日志的基础设置
logging.basicConfig(
    #INFO\WARNING\EROOR
    level=logging.INFO,
    format="%(asctime)s  - %(levelname)s - %(message)s)"
)

#创建一个日志实例，
logger = logging.getLogger("fastapi-demo")
#定义敏感字段黑名单集合 这些字段的值是不能明文打印到日志，防止信息泄露
SENSITIVE_KEYS={"password","pwd","token","authorization","access_token"}

#定义脱敏函数 把字典里面的敏感信息的值替换成**
def mask_sensitive_data(data:dict):
    if not isinstance(data,dict):
        return data
    new_data = {}
    for key,value in data.items():
        #把键全部转换成小写，和黑名单对比，不区分大小写
        if key.lower() in SENSITIVE_KEYS:
            new_data[key] = "***"
        else:
            new_data[key] = mask_sensitive_data(value)

    return new_data


app = FastAPI(title="日志演示")

#注册全局http中间件，每一次http请求进来 都会优先走这个函数
@app.middleware("http")
async def log_request_middleware(request: Request,call_next):
    start_time = time.time()
    client_ip = request.client.host if request.client else "unknown"
    method = request.method
    url_path = request.url.path

    try:
        response = await call_next(request)
        duration = round((time.time() - start_time), 4)
        status_code = response.status_code
        logger.info(f"请求日志：| IP:{client_ip} | {method} {url_path} | 状态：{status_code} | 耗时：{duration}s")
        return response
    except Exception as e:
        duration = round((time.time() - start_time), 4)
        logger.info(f"请错误日志：| IP:{client_ip} | {method} {url_path}  | 耗时：{duration}s 异常：{e}",exc_info=True)
        raise e


#使用basemodel定义登录请求体模型
class LoginSchema(BaseModel):
    username: str
    password: str


#注册登录接口
@app.post("/login")
async def login(login_body:LoginSchema):
    body_dict = login_body.model_dump()
    safe_body = mask_sensitive_data(body_dict)

    logger.info(f"业务日志：登录提交内容：{safe_body}")
    if body_dict.get("username")=="admin"  and body_dict.get("password")=="123456":
        logger.info(f"业务日志：用户：{body_dict['username']} 登录成功！！！")
        return {"msg":"登录成功！！！"}
    raise HTTPException(status_code=400,detail="账号密码错误！！！")

#注册删除用户的二姐宫口
@app.post("/user/delete")
async def delete_user():
    logger.warning("业务日志，执行删除用户操作！！！")
    return {"msg":"删除完成！！！！"}

@app.get("/error-test")
async def error_test():
    1 /0
    return {}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8000)