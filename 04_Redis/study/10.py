import json
from typing import Annotated, Any, TypedDict

import redis
from fastapi import FastAPI, Depends, HTTPException
from langchain_core.messages import AIMessage,HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.redis import RedisSaver
from pydantic import BaseModel


#定义全局agent状态
class OverallState(TypedDict):
    messages : list
    count : int


#构建redis业务存储会话
redis = redis.Redis(host="127.0.0.1", port = 6379, password = "123456", decode_responses = True, db=0)

#定义函数 保存业务会话到redis 对外提供前端展示
def save_redis_session(thread_id : str, title: str, msg_list : list):
    #定义数据结果
    data = {
        "title" : title,
        "chat_list" : msg_list
    }
    #将会话数据 存储到redis中
    redis.set(f"redis:session:{thread_id}",json.dumps(data, ensure_ascii=False), ex=7*25)


#定义函数， 根据thredad_id 读取业务会话数据
def get_session(thread_id : str):
    raw = redis.get(f"redis:session:{thread_id}")
    return json.loads(raw)


#定义图节点函数，每一轮对话立流转，都执行该函数
def chat_step(state: OverallState):
    new_msg  = AIMessage(content=f"我收到了，当前对话次数：{state['count']+1}")
    return {
        "messages" : state["messages"] + [new_msg],
        "count" : state["count"] + 1
    }

#实例化图结构 
builder = StateGraph(OverallState)
#添加节点
builder.add_node("chat", chat_step)
#添加对应的变
builder.set_entry_point("chat")

#定义app实例
app = FastAPI(title = "langgraph+redis 结合学习")


#定义请求体模型，语数前端调用 chat接口传递的数据结构
class ChatReq(BaseModel):
    thread_id : str
    user_input : str
    title : str = "新对话"


#定义相关的接收接口
@app.post("/chat")
def chat(req: ChatReq):
    if not req.thread_id:
        raise HTTPException(status_code=400, detail="thread_id 不能为空")
    config = {"configurable":{"thread_id" : "thread_001"}}

    with RedisSaver.from_conn_string("redis://:123456@127.0.0.1:6379") as checkpointer:
        checkpointer.setup()
        graph = builder.compile(checkpointer=checkpointer)
        existing = checkpointer.get(config)
        if existing:
            input_state = existing["channel_values"]
            input_state["messages"].append(HumanMessage(content=req.user_input))
        else:
            input_state = {"messages":[HumanMessage(content=req.user_input)],
                           "count":0}
        result = graph.invoke(input_state, config=config)

        #写入会话层redis 专门给前端展示用
        show_msg_list=[]
        for m in result["messages"]:
            show_msg_list.append({
                "type":m.type,
                "content":m.content
            })
        #调用封装好的函数 把简化后的会话存入业务redis
    save_redis_session(thread_id=req.thread_id,title=req.title,msg_list=show_msg_list)
    return {
        "thread_id":req.thread_id,
        "session_title":req.title,
        "show_chat":show_msg_list,
        "count":result["count"]
    }

#新增get接口 专门读取业务绘画
@app.get("/biz-session/{thread_id}")
def read_biz_session(thread_id:str):
    session_data = save_redis_session(thread_id)
    if not session_data:
        raise HTTPException(status_code=404,detail="业务会话不存在！！！")
    return session_data
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

