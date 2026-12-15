import uvicorn
from fastapi import FastAPI,HTTPException
import redis
#1.实例化FastAPI应用
app = FastAPI()

#1.创建redis客户端对象
r = redis.Redis(host="127.0.0.1", port=6379, db=0,password="123456", decode_responses=True)

#定义模拟函数 拿到当前的用户ID
def get_current_user_id():
    return 1001

#设置会话key
owner_key="chat_owner:sess_001"
msg_key="chat_msg:sess_001"

#写入归属标记
r.set(owner_key,"1001")
r.delete(msg_key)
r.rpush(msg_key,'{"role":"user","content":"你好！！！"}')
r.rpush(msg_key,'{"role":"assistant","content":"你好呀！有什么可以帮到您？"}')

#定义get接口 写到路径参数 用来查询历史聊天
@app.get("/chat/history/{session_id}")
def get_chat_history(session_id: str):
    current_uid = get_current_user_id()
    owner_key = f"chat_owner:{session_id}"
    belong_uid = r.get(owner_key)

    if belong_uid is None or int(belong_uid) != current_uid:
        raise HTTPException(status_code=403,detail="无权访问该会话！！！")

    history_key = f"chat:msg:{current_uid}:{session_id}"
    history = r.lrange(history_key, 0, -1)
    return {"session_id":session_id,"history":history}

if __name__ == '__main__':
    uvicorn.run(app, host="127.0.0.1", port=8000)