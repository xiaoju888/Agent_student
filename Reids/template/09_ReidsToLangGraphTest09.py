from typing import TypedDict, List

from fastapi import FastAPI, HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.redis import RedisSaver
from langgraph.graph import StateGraph
from pydantic import BaseModel


#1.定义agentstate 使用typeddict自定义图运行状态
class AgentState(TypedDict):
    messages:List
    count:int

#定义图里面的节点函数 chat_step 每一轮对话都会执行这个节点
def chat_step(state:AgentState):
    #构造AI回复消息
    new_msg = AIMessage(content=f"我收到了，当前对话次数：{state['count'] + 1}")
    return {
        "messages":state["messages"] + [new_msg],
        "count":state["count"] + 1
    }

#实例化状态图构建器 绑定我们刚刚定义好的状态类型
builder = StateGraph(AgentState)

builder.add_node("chat",chat_step)
builder.set_entry_point("chat")

app = FastAPI(title="langgraph 断点续跑服务")

#定义请求体模型
class ChatReq(BaseModel):
    thread_id: str
    user_input: str

#定义接口 接收对话请求
@app.post("/chat")
def chat(req:ChatReq):
    if not req.thread_id:
        raise HTTPException(status_code=400,detail="thread_id 不能为空！！！！")
    config={"configurable":{"thread_id":req.thread_id}}

    #使用with上下文管理器 拿到redissaver实例 同步上下文
    with RedisSaver.from_conn_string("redis://:123456@127.0.0.1:6379") as checkpointer:
        #setup 初始化redis里面需要的索引、幂等执行，索引存在就不会重复创建
        checkpointer.setup()
        #编译状态图：改在我们的redis检查点存储 开启状态持久化
        graph = builder.compile(checkpointer=checkpointer)
        #根据config读取redis中已经保存好的历史检查点
        existing = checkpointer.get(config)
        if existing:
            #取出保存的状态数据
            input_state = existing["channel_values"]
            input_state["messages"].append(HumanMessage(content=req.user_input))
        else:
            input_state={
                "messages":[HumanMessage(content=req.user_input)],
                "count":0
            }
        result = graph.invoke(input_state, config=config)
    return {
        "thread_id": req.thread_id,
        "messages": result["messages"],
        "count": result["count"]
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)