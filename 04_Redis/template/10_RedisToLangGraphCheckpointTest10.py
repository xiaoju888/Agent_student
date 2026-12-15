import json
from typing import TypedDict, List

import redis
from fastapi import FastAPI, HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.redis import RedisSaver
from langgraph.graph import StateGraph
from pydantic import BaseModel


#1.定义agentstate
class AgentState(TypedDict):
    messages: List
    count: int

#构建独立的业务redis 会话层 给前端展示的
biz_redis = redis.Redis(host="127.0.0.1", port=6379, db=1, password="123456", decode_responses=True)


#定义函数 保存业务会话到redis 对外提供给前端展示
def save_biz_session(thread_id:str,title:str,msg_list:list):
    data={
        "title":title,
        "chat_list":msg_list
    }
    biz_redis.set(f"biz:session:{thread_id}",json.dumps(data),ex=1*24*60*60)

#d定义函数 根据thread_id 读取业务会话数据
def get_biz_session(thread_id:str):
    raw = biz_redis.get(f"biz:session:{thread_id}")
    return json.loads(raw)if raw else None

#定图里面的节点函数 每一轮对话流转 都执行
def chat_step(state:AgentState):
    new_msg = AIMessage(content=f"我收到了，当前对话次数：{state['count'] + 1}")
    return {
        "messages":state["messages"]+[new_msg],
        "count":state["count"]+1
    }


#实例化图状态构建器
builder = StateGraph(AgentState)

builder.add_node("chat",chat_step)
builder.set_entry_point("chat")

app = FastAPI(title="两套存储分工演示：业务会话 + checkpointer")


#定义请求体模型 约束前段调用 chat接口传递的数据结构
class ChatReq(BaseModel):
    thread_id: str
    user_input: str
    title: str="新对话"

#定义接口 接收对话请求
@app.post("/chat")
def chat(req:ChatReq):
    if not req.thread_id:
        raise HTTPException(status_code=400,detail="thread_id不能为空！！！")
    config = {"configurable":{"thread_id":req.thread_id}}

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
    save_biz_session(thread_id=req.thread_id,title=req.title,msg_list=show_msg_list)
    return {
        "thread_id":req.thread_id,
        "session_title":req.title,
        "show_chat":show_msg_list,
        "count":result["count"]
    }

#新增get接口 专门读取业务绘画
@app.get("/biz-session/{thread_id}")
def read_biz_session(thread_id:str):
    session_data = get_biz_session(thread_id)
    if not session_data:
        raise HTTPException(status_code=404,detail="业务会话不存在！！！")
    return session_data
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)