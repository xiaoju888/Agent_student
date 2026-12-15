import json
import redis
import uuid

# 1.创建redis客户端
redis = redis.Redis(host="127.0.0.1", port=6379, password = "123456", decode_responses=True)

#模拟用户编号
user_id = 1001
#调用uuid生成一串唯一标识
session_id = str(uuid.uuid4())

#设置key的名称
session_key = f"session:{user_id}:{session_id}"
chat_key = f"chat:{user_id}:{session_id}"

#定义过期时间
SEVEN_DAY = 7*24*60*60

# 1.存入会话信息， 设置过期时间
session_data = {
    "user_id" : user_id,
    "session_id" : session_id,
    "title" : "redis 学习"
}

redis.set(session_key, json.dumps(session_data))
redis.lpush(chat_key, json.dumps({"role":"user", "content":"你好"}))
redis.expire(chat_key,SEVEN_DAY)

print("========刚创建，查看剩余的存活时间======")
print(f"session_key ttl : {redis.ttl(session_key)}")
print(f"chat_key ttl : {redis.ttl(chat_key)}")


print("==========模拟排名发送信息， 做续期，实现不活跃自动清理的效果")
new_msg = {"role":"assistant", "content":"收到您的信息"}
redis.rpush(chat_key, json.dumps(new_msg))
redis.expire(session_key, SEVEN_DAY)

print("============用户发送信息后，续期至后的TTL")
print(f"session_key : ttl{redis.ttl(session_key)}")
print(f"chat_key : ttl{redis.ttl(chat_key)}")

print("======持久化过期设置为永久，返回结果为-1")
redis.persist(session_key)
print(f"session_key ttl: {redis.ttl(session_key)}")

print("==============第四部分，读取会话=======")
val = redis.get(session_key)
print(json.loads(val))