from typing import Annotated,Any,TypedDict, List
from fastapi import FastAPI, Depends, HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.redis import RedisSaver
from langgraph.graph import StateGraph,START, END
from pydantic import BaseModel


#定义图的全局State
class OverallState(TypedDict):
    messages : List
    count : int

#定义图节点
def chat_step(state : OverallState):
    #构造AI回复消息
    new_msg = AIMessage(content=f"我收到了，当前会话次数{state["count"]+1}")
    return {
        "msg"  : new_msg,
        "count" : state["count"]+1
    }

#实例化图结构
builder = StateGraph(OverallState)

builder.add_node("chat",chat_step)
builder.set_entry_point("chat")

app = FastAPI(title = "langgrpah断点续跑服务")

#定义请求体模型
class ChatRequest(BaseModel):
    thread_id : str
    user_input : str

@app.post("/chat/")
def chat(req: ChatRequest):
    if not req.thread_id:
        raise HTTPException(status_code=400, detail="thread_id 不能为空")

    config = {"configurable":{"thread_id":req.thread_id}}

    #使用with上下文管理器， 拿到redissaver实例， 同步上下文
    with RedisSaver.from_conn_string("redis://127.0.0.1:6379/0") as checekpointer:
        #编译状态图， 让图开启检查点存储， 开启持久化存储
        graph = builder.compile(config = config)
        #根据cofig读取redis中已经保存好的历史检查点
        existging = checekpointer.get(config, None)
        if existging:
            #取出保存的状态数据
            input_state = existging["channel_values"]
            input_state["messages"].appends(HumanMessage(content=req.user_input))

        else:
            input_state={
                "messages":[HumanMessage(content=req.user_input)],
                "count" : 0
            }
        result = graph.invoke(input_state, config=config)
    return {
        "thread_id" : req.thread_id,
        "messages" : result["messages"],
        "count" : result["count"]
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)