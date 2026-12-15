from fastapi import FastAPI,Depends
from typing_extensions import Annotated
import redis
from fastapi.testclient import TestClient

#1.创建redis连接池，统一管理redis连接，
#连接池提前维护连接，多个http请求复用，避免频繁创建、销毁连接，提升高并发性能
redis_pool = redis.ConnectionPool(host="127.0.0.1", port=6379, db=0, decode_responses=True, password="123456")

#定义依赖函数：用来获取redis客户端
def get_redis():
    r = redis.Redis(connection_pool=redis_pool)
    try:
        yield r
    finally:
        pass

#实例化fastapi应用对象
app = FastAPI()

#定义get接口
@app.get("/test-redis")
def get_redis_demo(redis_client:Annotated[redis.Redis,Depends(get_redis)]):
    redis_client.set("demo_key","hello redis",ex=60)
    val = redis_client.get("demo_key")
    return {"msg":val}

#构建测试客户端，用来模拟浏览器发送http请求
client = TestClient(app)

#定义测试函数：名字已test_开头 pytest 识别它为测试用例
def test_api_redis():
    resp = client.get("/test-redis")
    assert resp.status_code == 200
    data = resp.json()
    assert data["msg"] == "hello redis"
    print("测试结果：",data)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8000)