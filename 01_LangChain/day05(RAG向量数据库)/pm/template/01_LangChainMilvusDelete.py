from pathlib import Path
from pymilvus import MilvusClient

#1.实例化客户端对象
client = MilvusClient(uri=str(Path(__file__).resolve().parents[2] / "am" / "template" / "milvus_demo.db"))

# #删除方式：1 根据主键ID删除
# res = client.delete(collection_name="demo_collection", ids=[1])
#
# print(res)
#
# print("==========2.三处的方式2：filter过滤条件删除")
# res2 = client.delete(collection_name="demo_collection", filter='text LIKE "%第%"')
# print(res2)

client.describe_collection("demo_collection")

print(client.describe_collection("demo_collection"))
# 现在可以查询了
check = client.query(
    collection_name="demo_collection",
    filter='text like "第%"',
    output_fields=["id", "text"]
)

print(check)

