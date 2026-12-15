import redis
import json
import time


# 1.创建Redis客户端对象
r = redis.Redis(
    host="127.0.0.1",
    port=6379,
    password="123456",
    decode_responses=True
)

# 2.定义会话信息
seven_day = 7 * 24 * 60 * 60
session_id = "session_001"
user_id = "u_001"

# 3.定义对应的key
session_key = "session:{}:{}".format(user_id, session_id)
chat_key = "chat:{}:{}".format(user_id, session_id)

# 4.创建会话信息，使用Hash结构存储
r.hset(session_key, mapping={
    "session_id": session_id,
    "user_id": user_id,
    "title": "学习Redis",
    "create_time": time.time(),
    "last_time": time.time()
})

# 设置会话过期时间
r.expire(session_key, seven_day)

# 5.创建用户消息
msg1 = json.dumps({
    "role": "user",
    "content": "什么是会话？",
    "time": time.time()
}, ensure_ascii=False)

# 将用户消息追加到列表尾部
r.rpush(chat_key, msg1)
r.expire(chat_key, seven_day)

# 6.创建AI回复消息
msg2 = json.dumps({
    "role": "assistant",
    "content": "会话就是会话",
    "time": time.time()
}, ensure_ascii=False)

# 将AI消息追加到列表尾部
r.rpush(chat_key, msg2)

# 7.更新会话最后活跃时间
r.hset(session_key, "last_time", time.time())

# 重新设置过期时间
r.expire(session_key, seven_day)
r.expire(chat_key, seven_day)

# 8.读取会话信息
session_val = r.hgetall(session_key)

# 9.读取所有聊天记录
chat_val = r.lrange(chat_key, 0, -1)

# 将JSON字符串转换为字典
chat_val = [json.loads(msg) for msg in chat_val]

# 10.输出结果
print("会话信息：{}".format(session_val))
print("聊天记录：{}".format(chat_val))