import redis
import json

# 1. 创建 Redis 客户端对象
# decode_responses=True 确保返回的是字符串(str)而不是字节(bytes)
r = redis.Redis(host="127.0.0.1", port=6379, db=0, password="123456", decode_responses=True)

#2.定义会话编号
session_id="sess_001"
msg_key=f"session:msg:{session_id}"
MAX_HISTORY=10

#定义函数 接收用户新提问，组装给大模型的消息列表
def build_messages(new_user_input:str):
    # 1.读取列表 取列表最后的10条，
    history_raw = r.lrange(msg_key, -MAX_HISTORY, -1)
    #循环遍历取出的字符串
    history = [json.loads(item) for item in history_raw]
    #初始化消息数组，在哪放system提示词 用来设定大模型的角色
    messages=[
        {"role":"system","content":"你是一个Python讲师，讲解通俗易懂"}
    ]
    for msg in history:
        messages.append({"role":msg["role"],"content":msg["content"]})
    messages.append({"role":"user","content":new_user_input})
    return messages


res = build_messages("刚才我们讲的redis依赖是什么？")
print(res)