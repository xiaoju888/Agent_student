"""

综合项目：fastapi+redis+langgraph+langchain

两个redis职责：
1.checkpoint：db0 保存langgraph图运行快照 用于多轮对话恢复
2.业务会话层：db1：保存会话标题和前端展示用的聊天记录



"""

import os
from typing import TypedDict, Annotated, Any

import redis
from dotenv import load_dotenv
import logging
import json

from fastapi import FastAPI, HTTPException
from langchain.chat_models import init_chat_model
from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.checkpoint.redis import RedisSaver
from langgraph.graph import add_messages, StateGraph,START,END
from pydantic import BaseModel
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import FileResponse

#1.加载环境变量
load_dotenv()
#配置日志基础设置：日志级别为info 同时自定义日志输出格式 包括 时间、级别、模块、消息
logging.basicConfig(level=logging.INFO,format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

#初始化大模型对象
llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"), temperature=0.7)


#定义redis的配置：
REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "123456")


#拼接checkpointer的redis连接地址 执行数据库0 专门给langgraph保存图快照
CHECKPOINT_REDIS_URL=f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/0"

#创建业务层redis连接实例 使用db1 和检查点数据物理隔离 分开维护
biz_redis = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=1, password=REDIS_PASSWORD, decode_responses=True)


#定义常量：会话保存有效期还有最多保留的数据条数
SESSION_EXPIRE=7*47*60*60
MAX_HISTORY_SIZE=10

#图状态定义
class AgentState(TypedDict):
    messages:Annotated[list[AnyMessage],add_messages]

#业务会话层
def save_biz_session(thread_id:str,title:str,chat_list:list[dict[str,str]])->None:
    data={
        "title":title or "新对话",
        "chat_list":chat_list[-MAX_HISTORY_SIZE:]
    }
    #在业务redis写入数据
    biz_redis.set(
        f"biz:session:{thread_id}",
        json.dumps(data,ensure_ascii=False),
        ex=SESSION_EXPIRE
    )

def get_biz_session(thread_id:str)->dict[str,Any] | None:
    raw = biz_redis.get(f"biz:session:{thread_id}")
    return json.loads(raw) if raw else None


#定义langgraph节点
def llm_chat_step(state:AgentState)->AgentState:
    logger.info("调用大模型，当前消息数：%d",len(state["messages"]))

    try:
        resp = llm.invoke(state["messages"])
    except Exception as e:
        logger.exception("调用大模型失败！！！")
        raise RuntimeError(f"大模型请求异常：{e}") from e
    logger.info("大模型返回成功！！！")
    return {"messages":[resp]}


#构建状态图
builder = StateGraph(AgentState)

builder.add_node("llm_chat",llm_chat_step)
builder.add_edge(START,"llm_chat")
builder.add_edge("llm_chat",END)


#定义fastapi应用
app = FastAPI(title="最终的项目！！！！！")

#注册跨域中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

#定义根路径接口
@app.get("/",include_in_schema=False)
def index()->FileResponse:
    html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat.html")
    return FileResponse(html_path)

#定义请求体模型 约束前端post/chat 传参结构
class ChatReq(BaseModel):
    thread_id: str
    user_input: str
    title: str="新对话"

@app.post("/chat")
def chat(req:ChatReq)->dict[str, Any]:
    thread_id = req.thread_id.strip()
    user_input = req.user_input.strip()
    if not thread_id or not user_input:
        raise HTTPException(status_code=400,detail="thread_id和user_input 不能为空！！！")
    title = req.title.strip() or "新对话"

    config={"configurable":{"thread_id":thread_id}}
    try:
    #使用with上下文管理器 请求结束自动释放资源
        with RedisSaver.from_conn_string(CHECKPOINT_REDIS_URL) as checkpointer:
            checkpointer.setup()
            graph = builder.compile(checkpointer=checkpointer)
            result = graph.invoke({"messages": [HumanMessage(content=user_input)]}, config=config, )
    except RuntimeError as e:
        raise HTTPException(status_code=500,detail=str(e)) from e
    except Exception:
        logger.exception("会话：%s 处理失败！！！",thread_id)
        raise HTTPException(status_code=500,detail="服务内部异常！！1") from None
    show_chat=[{"type":m.type,"content":m.content} for m in result["messages"]]
    save_biz_session(thread_id,title,show_chat)
    return {
        "thread_id":thread_id,
        "session_title":title,
        "show_chat":show_chat
    }


#定义get接口 根据thread_id读取业务会话 前端爱在历史聊天的时候用
@app.get("/biz-session/{thread_id}")
def read_biz_session(thread_id:str)->dict[str, Any]:
    try:
        session_data = get_biz_session(thread_id)
    except redis.RedisError as exc:
        logger.exception("读取业务会话失败！！！")
        raise HTTPException(status_code=500,detail="redis 不可用") from exc
    if not session_data:
        raise HTTPException(status_code=404,detail="业务会话不存在！！！")
    return session_data

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)