"""
FastAPI request 请求对象

什么是request？
    request就是客户端发给服务器这一次完整的请求代表
request中包含什么内容？
  1.请求基础信息
    request.method：拿到请求方式
    request.url：拿到完整请求地址，还可以单独拿路径、查询参数
    request.client：拿到客户端的IP地址和端口
    request.headers：获取请求头
  2.拿查询参数
    request.query_params 拿到全部的查询参数，适合参数不确定，动态获取的场景
  3.拿路径参数：
    request.path_params：拿到路由里面所有的路径参数
  4.原始请求体
    await request.body() 拿到原始字节
    await request.json() 可以把请求体解析成字典
  5.表单数据：
    await request.form()
"""
from fastapi import Request,FastAPI

app = FastAPI()

#注册一个get接口
@app.get("/test")

async def demo(req: Request):
    method = req.method
    #获取客户端IP地址，
    client_ip = req.client.host
    #从请求自带呢中获取 user-agent
    user_agent = req.headers.get("user-agent")
    #拿到本次请求完整的url地址
    url = str(req.url)
    #获取url后面携带的查询参数 ?a=1
    query = req.query_params

    return {
        "请求方式：":method,
        "客户端IP：":client_ip,
        "浏览器信息：":user_agent,
        "请求地址：":url,
        "查询参数：":dict(query)
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)