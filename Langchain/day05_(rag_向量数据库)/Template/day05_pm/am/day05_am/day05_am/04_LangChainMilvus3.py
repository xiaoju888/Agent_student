#查询实体：
#load_collection：把集合索引、数据载入内存 支持检索
#如果你长时间不用 可以调用 client.release_collection 释放内容
#插入insert 删除delete 不需要load 只有查询类结构强制要求加载
from pprint import pprint
from pymilvus import MilvusClient

#.1创建客户端
client = MilvusClient(uri="./milvus_demo.db")

#把目标集合全部加载到内存中
client.load_collection(collection_name="demo_collection")

#3.get 根据主键ID 做精确匹配 按照id直接拿单条./多条
res = client.get(collection_name="demo_collection", ids=[1, 2, 3], output_fields=["id", "vector", "text", "metadata"])

pprint(res)

print("=============query 按照过滤关条件做标量过滤查询  相当于sql的where条件查询===========")
resquery = client.query(
    collection_name="demo_collection",
    filter="id>5",  # 元数据过滤=metadata["source"]=="...文件地址"，
    output_fields=["id", "vector", "text", "metadata"]
)
pprint(resquery)