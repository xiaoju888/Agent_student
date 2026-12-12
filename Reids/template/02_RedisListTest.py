import redis
import json
from datetime import datetime

r = redis.Redis(host='127.0.0.1', port=6379, db=0,
            password="123456",decode_responses=True)


print("=-=================第一部分：string字符串 存完整会话快照 存JSON字符串=======")
session_key="session:sess_001:snapshot"

snapshot_data={
    "session_id":"sess_001",
    "user_id":1001,
    "title":"咨询订单问题",
    "create_time":datetime.now().strftime('%Y-%m-%d %H:%M:%S')
}

#把python字典转换成json字符串
r.set(session_key,json.dumps(snapshot_data))

#根据key读取字符串类型的值 拿到json字符串
snapshot = json.loads(r.get(session_key))

print(snapshot)

print("===============第二部分，hash哈希类型 单条消息结构化存储 适合一条记录多个字段========")
msg_key="message:msg_001"
r.hset(msg_key,mapping={
    "role":"user",
    "content":"你好，我要查订单",
    "time":datetime.now().strftime('%Y-%m-%d %H:%M:%S')
})

role = r.hget(msg_key, "role")
print("role:",role)
all_msg = r.hgetall(msg_key)
print("all_msg:",all_msg)

print("===============第三部分：list列表类型 保存一条会话多条聊天记录、有序===========")
list_key="message:list"
r.lpush(list_key,json.dumps({"role":"user","content":"你好"}))
r.lpush(list_key,json.dumps({"role":"assistant","content":"你好呀，请问有什么可以帮你？"}))
r.lpush(list_key,json.dumps({"role":"user","content":"帮我查订单"}))

history = r.lrange(list_key, 0, -1)
for item in history:
    print(json.loads(item))