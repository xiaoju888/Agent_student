import redis
import json
import uuid

#1.创建redis客户端对象
r = redis.Redis(host="127.0.0.1", port=6379, db=0,password="123456", decode_responses=True)
#模拟用户编号
user_id=1001
#调用uuid 生成一串唯一表示，转成字符串 作为当前会话id 防止多个会话ID重复冲突
session_id=str(uuid.uuid4())
#保存会话的基础信息
#session:{用户编号}:{会话编号}
session_key=f"session:{user_id}:{session_id}"
chat_key=f"chat:{session_id}:messages"

#定义常量 计算7天对应的总秒数
SEVENT_DAY=7*24*60*60

#1.存入会话信息，设置过期时间
session_data={
    "user_id":user_id,
    "session_id":session_id,
    "title":"Redis TTL 演示会话"
}

r.set(session_key,json.dumps(session_data),ex=SEVENT_DAY)

#网聊天记录里面追加一条消息
r.rpush(chat_key,json.dumps({"role":"user","content":"你好"}))
r.expire(chat_key,SEVENT_DAY)

print("=======刚创建，查看剩余的存活时间=========")
print(f"session_key ttl:{r.ttl(session_key)}")
print(f"chat_key ttl:{r.ttl(chat_key)}")

print("=========模拟排名估计发送新消息，做续期，实现不活跃自动清理的效果=========")
new_msg={"role":"assistant","content":"收到你的消息！！！"}
r.rpush(chat_key,json.dumps(new_msg))
r.expire(session_key,SEVENT_DAY)
r.expire(chat_key,SEVENT_DAY)

print("==========用户发消息之后，续期之后的TTL==========")
print(f"session_key ttl:{r.ttl(session_key)}")

print("===========第三部分：取消过期设置=-=============")
r.persist(session_key)

print(f"session_key ttl:{r.ttl(session_key)}")

print("===========第四部分：读取会话============")
val = r.get(session_key)
print(val)