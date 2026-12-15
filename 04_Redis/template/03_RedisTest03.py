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

session_info={
    "user_id:":user_id,
    "session_id:":session_id,
    "session_key:":session_key,
    "title":"大名问答会话",
    "create_time":"2026-12-11 13:44:44"
}

r.set(session_key,json.dumps(session_info))

#保存这个会话的聊天记录
chat_key=f"chat:{session_id}:messages"
msg1={"role":"user","content":"Redis键怎么设计的？"}
msg2={"role":"assistant","content":"用前缀+id的方式，防止覆盖！！！"}

r.rpush(chat_key,json.dumps(msg1))
r.rpush(chat_key,json.dumps(msg2))

print("==========会话基础信息-===========")
raw_session = r.get(session_key)
print(json.loads(raw_session))

print("=========聊天历史===================")
msg_list = r.lrange(chat_key, 0, -1)
for m in msg_list:
    print(json.loads(m))

print("========不同用户、不同会话  key互相隔离，不会发生覆盖==========")
user_id2=1002
session_id2=str(uuid.uuid4())
session_key2=f"session:{user_id2}:{session_id2}"
r.set(session_key2,json.dumps({"title":"另一个会话！！！！"}))

print("=======第二个用户会话key=============")
print(session_key2)