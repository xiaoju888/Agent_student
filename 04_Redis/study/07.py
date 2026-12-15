import redis
import json


# 1.创建redis客户端对象
redis = redis.Redis(host="127.0.0.1", port=6379, password="123456", decode_responses=True)

#定义相关参数
session_id = "session_001"
user_id = "user_001"

# 定义相关的会话分类
session_key = f"session:{user_id}:{session_id}"
chat_key = f"chat:{user_id}:{session_id}"
seven_dat = 7*24*60*60

# 定义函数， 接收用户的新提问，组装成大模型的消息列表
def builde_messages(new_user_input : str):
    #1.读取列表， 取出列表的最后10条
    history_raw = redis.lrange(session_key,0,-1)
    #循环遍历取出字符串
    history = [json.loads(raw) for raw in history_raw]
    #初始化消息数组
    messgaes = [
        {"role":"system","content":"你是一个python讲师，讲解通俗易懂"}
    ]
    for msg in history:
        messgaes.append({"role":msg["role"],"content":msg["content"]})

    return messgaes

res = builde_messages("刚才讲的redis依赖是什么")
print(res)