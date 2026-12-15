import redis

#创建Redis连接
r = redis.Redis(
    host="127.0.0.1",
    port=6379,
    db=0,
    decode_responses=True
)

#测试连接
print(r.ping())

#查看已加载模块
print(r.module_list())

#测试Search功能
print(r.execute_command("FT._LIST"))

#测试JSON功能
print(r.json().set("test_json", "$", {"name":"张三"}))
print(r.json().get("test_json"))