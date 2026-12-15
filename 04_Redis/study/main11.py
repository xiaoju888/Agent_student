from typing import Annotated, Any, TypedDict
import logging
from pydantic import BaseModel
import json
from dotenv import load_dotenv
import os

from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, AnyMessage
from langgraph.graph import START, END, StateGraph, add_messages
from langgraph.checkpoint.redis import RedisSaver
import redis
from fastapi import FastAPI, HTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import FileResponse


#加载env环境
load_dotenv()

#定义相关的会话日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s-%(filename)s:%(lineno)s-%(name)s-%(levelname)s-%(message)s"
)

logger = logging.getLogger(__name__)


#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2,
    temperature = 1
)


#创建全局state
class OverallState(TypedDict):
    messages : Annotated[list[AnyMessage], add_messages]


#定义Redis检查点连接字符串
DATABASEURL = "redis://127.0.0.1:6379/0"

#创建业务会话Redis客户端
r = redis.Redis(
    host="127.0.0.1",
    port=6379,
    db=1,
    decode_responses=True
)
#定义会话有效期和历史消息数量
EXPIRE_DATE = 7 * 24 * 60 * 60
HISTORY_COUNT = 10


#保存业务会话
def save_business_session(thread_id:str, title:str, chat_list:list[dict[str,Any]]) -> None:

    data = {
        "title":title or "新对话",
        "chat_list":chat_list[-HISTORY_COUNT:]
    }

    #序列化业务数据并设置过期时间
    r.set(
        "business:{}:session".format(thread_id),
        json.dumps(data, ensure_ascii=False),
        ex=EXPIRE_DATE
    )


#读取业务会话
def get_business_session(thread_id:str) -> dict[str,Any] | None:

    raw = r.get("business:{}:session".format(thread_id))

    return json.loads(raw) if raw is not None else None


#定义LangGraph图节点
def llm_chat_step(state:OverallState) -> OverallState:

    logger.info("调用大模型，当前消息数：{}".format(len(state["messages"])))

    try:
        resp = llm_ai.invoke(state["messages"])

    except Exception as e:
        logger.exception("调用大模型失败")
        raise RuntimeError("大模型请求异常") from e

    logger.info("大模型调用成功")

    return {"messages":[resp]}


#构建图结构
builder = StateGraph(OverallState)

#添加图节点
builder.add_node("chat", llm_chat_step)

#添加图边
builder.add_edge(START, "chat")
builder.add_edge("chat", END)


#构建FastAPI应用实例
app = FastAPI(title="redis+fastapi train")


#注册跨域中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


#获取当前文件所在目录
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


#定义根路径接口
@app.get("/", include_in_schema=False)
def index() -> FileResponse:

    html_path = os.path.join(BASE_DIR, "chat.html")

    return FileResponse(html_path)


#定义前端请求数据结构
class Chat_Request(BaseModel):
    thread_id : str
    title : str = "新对话"
    user_input : str


#定义聊天接口
@app.post("/chat")
def chat(req:Chat_Request) -> dict[str,Any]:

    #清洗请求参数
    thread_id = req.thread_id.strip()
    user_input = req.user_input.strip()

    #校验必填参数
    if not thread_id or not user_input:
        raise HTTPException(
            status_code=400,
            detail="thread_id和user_input不能为空"
        )

    title = req.title.strip() or "新对话"

    #定义图运行的会话配置
    config = {"configurable":{"thread_id":thread_id}}

    try:

        #创建Redis检查点管理器
        with RedisSaver.from_conn_string(DATABASEURL) as checkpointer:

            #初始化检查点存储结构
            checkpointer.setup()

            #编译图并绑定检查点管理器
            graph = builder.compile(checkpointer=checkpointer)

            #执行图并恢复历史状态
            result = graph.invoke(
                {"messages":[HumanMessage(content=user_input)]},
                config=config
            )

        #将消息对象转换为字典列表
        show_chat = [
            {"type":m.type,"content":m.content}
            for m in result["messages"]
        ]

        #保存业务会话
        save_business_session(thread_id, title, show_chat)

    except RuntimeError as e:
        logger.exception("大模型处理异常")
        raise HTTPException(status_code=500, detail="大模型处理异常") from e

    except Exception as e:
        logger.exception("会话：{} 处理失败".format(thread_id))
        raise HTTPException(status_code=500, detail="服务内部异常") from e

    #返回前端所需的数据
    return {
        "thread_id":thread_id,
        "session_title":title,
        "show_chat":show_chat
    }


#根据thread_id读取业务会话
@app.get("/redis_session/{thread_id}")
def get_redis_session(thread_id:str) -> dict[str,Any]:

    try:
        session_data = get_business_session(thread_id)

    except redis.RedisError as e:
        logger.exception("读取业务会话失败")
        raise HTTPException(status_code=500, detail="Redis不可用") from e

    if session_data is None:
        raise HTTPException(status_code=404, detail="业务会话不存在")

    return session_data


