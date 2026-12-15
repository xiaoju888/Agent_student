from fastapi import FastAPI,Path

app = FastAPI()

#注册一个get请求接口 路径是 /user/{user_id}
# @app.get("/user/{user_id}")
# def get_user(user_id: int):
#     return {"user_id": user_id}


# #需求：写一个接口 我要做判断：用户编号  不能是负数，必须大于0
# @app.get("/user/{user_id}")
# def get_user(user_id:int =Path(gt=0)):
#     return {"user_id":user_id}
# #除了 gt大于，还有：
# #ge：大于等于
# #lt：小于
# #le：小于等于


#字符串类型的丼参数 可以限制长度：“
@app.get("/goods/{goods_name}")
def get_goods(goods_name:str = Path(min_length=2,max_length=20)):
    return {"goods_name":goods_name}


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)