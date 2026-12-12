import redis
import json
from datetime import datetime

redis = redis.Redis(
    host = "127.0.0.1",
    port = 6379,
    password = "123456",
    db = 0,
    #设置开启自动解码，reids默认返回字节， 开启后 返回字符创
    decode_responses=True
)

session_key = "session:chat"
data = {
    "session_id" : "session_01",
    "user_id" : 1001,
    "title" :"订单咨询问题",
    "create_time": datetime.now().strftime("%Y-%m-%d %h:%M:%S")
}

#python字典转换为json
redis.set(session_key, json.dumps(data))

result = json.load(redis.get(session_key))

print(result)