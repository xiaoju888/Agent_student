"""
需求：
1.写一个最简单的fastapi服务，启动之后可以访问首页接口
2.写一个路径参数接口，根据物品id查询商品信息
3.写一个查询参数接口，根据关键词，页码搜索物品
4.利用类型提示 自动校验 id必须是数字
5.自带/docs在线文档，浏览器可以直接测试
http://127.0.0.1/item/10001{item_id}
"""


from fastapi import FastAPI
#创建fastapi实例
app = FastAPI(title="我的第一个FastAPI项目", version="1.0")

#2.定义根路径接口
@app.get("/")
def index():
    return {"msg":"欢迎来到FastAPI入门！！1 这是首页接口"}

#2.定义路径参数接口
@app.get("/items/{item_id}")
def get_item(item_id:int):
    return {
        "item_id":item_id,
        "name":f"编号为：{item_id}的商品",
        "desc":"这是路径参数演示接口"
    }

#定义参数接口
@app.get("/search")
def search_item(keyword:str,page:int =1):
    return {
        "keyword":keyword,
        "page":page,
        "msg":f"正在搜索【{keyword}】，当前第{page}页"
    }