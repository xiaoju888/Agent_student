from typing import Annotated, Any, TypedDict
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from uuid import uuid4
import logging
import json
import os
import time

import redis
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends, Cookie, Request
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from langchain.chat_models import init_chat_model
from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.checkpoint.redis import RedisSaver


#加载环境变量
load_dotenv()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

#配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s-%(filename)s:%(lineno)s-%(levelname)s-%(message)s"
)
logger = logging.getLogger(__name__)

#JWT配置
SECRET_KEY = os.environ["SECRET_KEY"]
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

#模拟用户数据库
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
fake_user_db = {
    "zhangsan": {
        "user_id":1001,
        "username":"zhangsan",
        "hashed_password":pwd_context.hash("123456")
    },
    "lisi": {
        "user_id":1002,
        "username":"lisi",
        "hashed_password":pwd_context.hash("123456")
    }
}

#生成JWT访问令牌
def create_access_token(username:str):

    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    data = {"sub":username, "exp":expire}

    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


#解析Cookie中的JWT
def get_user_by_token(token:str | None):

    if not token:
        return None

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None

    return fake_user_db.get(payload.get("sub"))


#登录身份校验依赖
def get_current_user(access_token:Annotated[str | None, Cookie()] = None):

    user = get_user_by_token(access_token)

    if user is None:
        raise HTTPException(status_code=401, detail="请先登录")

    return user


#初始化大模型
llm_ai = init_chat_model(
    model="deepseek-flash",
    model_provider="openai",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    timeout=30,
    max_retries=2,
    temperature=1
)

#Redis DB0：LangGraph检查点
DATABASEURL = "redis://127.0.0.1:6379/0"

#Redis DB1：业务会话
r = redis.Redis(host="127.0.0.1", port=6379, db=1, decode_responses=True)


#保存业务会话及更新索引
def save_business_session(user_id:int, session:dict):

    thread_id = session["thread_id"]
    session["update_time"] = time.time()

    with r.pipeline() as pipe:
        pipe.set(
            "business:{}:{}:session".format(user_id, thread_id),
            json.dumps(session, ensure_ascii=False)
        )
        pipe.zadd(
            "business:{}:sessions".format(user_id),
            {thread_id:session["update_time"]}
        )
        pipe.execute()


#查询业务会话，同时校验会话归属
def get_business_session(user_id:int, thread_id:str):

    raw = r.get("business:{}:{}:session".format(user_id, thread_id))

    if raw is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    return json.loads(raw)


#创建全局State
class OverallState(TypedDict):
    messages : Annotated[list[AnyMessage], add_messages]


#定义聊天节点
def llm_chat_step(state:OverallState):

    logger.info("调用大模型，当前消息数：{}".format(len(state["messages"])))
    resp = llm_ai.invoke(state["messages"])

    return {"messages":[resp]}


#构建图结构
builder = StateGraph(OverallState)
builder.add_node("chat", llm_chat_step)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)


#应用生命周期管理
@asynccontextmanager
async def lifespan(app:FastAPI):

    with RedisSaver.from_conn_string(DATABASEURL) as checkpointer:

        checkpointer.setup()

        #保存全局检查点管理器和编译后的图
        app.state.checkpointer = checkpointer
        app.state.graph = builder.compile(checkpointer=checkpointer)

        yield

    r.close()


app = FastAPI(title="Redis AI聊天系统", lifespan=lifespan)


#请求体模型
class Login_Request(BaseModel):
    username : str
    password : str


class Chat_Request(BaseModel):
    thread_id : str
    user_input : str


#返回登录页面
@app.get("/", include_in_schema=False)
@app.get("/login.html", include_in_schema=False)
def login_page():

    return FileResponse(os.path.join(BASE_DIR, "login.html"))


#登录接口
@app.post("/login")
def login(req:Login_Request):

    user = fake_user_db.get(req.username.strip())

    if not user or not pwd_context.verify(req.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="账号或密码错误")

    token = create_access_token(user["username"])

    #将JWT写入浏览器Cookie
    response = JSONResponse({"msg":"登录成功"})
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="strict",
        secure=False,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

    logger.info("用户{}登录成功".format(user["username"]))

    return response


#受保护的聊天页面
@app.get("/chat.html", include_in_schema=False)
def chat_page(access_token:Annotated[str | None, Cookie()] = None):

    user = get_user_by_token(access_token)

    if user is None:
        return RedirectResponse(url="/login.html", status_code=303)

    return FileResponse(
        os.path.join(BASE_DIR, "chat.html"),
        headers={"Cache-Control":"no-store"}
    )


#退出登录
@app.post("/logout")
def logout():

    response = JSONResponse({"msg":"退出成功"})
    response.delete_cookie("access_token")

    return response


#查询当前用户
@app.get("/user/info")
def user_info(current_user:dict = Depends(get_current_user)):

    return {"username":current_user["username"]}


#创建会话
@app.post("/session")
def create_session(current_user:dict = Depends(get_current_user)):

    session = {
        "thread_id":uuid4().hex,
        "title":"新对话",
        "chat_list":[],
        "create_time":time.time()
    }

    save_business_session(current_user["user_id"], session)

    return session


#获取当前用户的会话列表
@app.get("/sessions")
def get_sessions(current_user:dict = Depends(get_current_user)):

    user_id = current_user["user_id"]
    thread_ids = r.zrevrange("business:{}:sessions".format(user_id), 0, -1)
    sessions = []

    for thread_id in thread_ids:
        raw = r.get("business:{}:{}:session".format(user_id, thread_id))

        if raw is not None:
            session = json.loads(raw)
            sessions.append({
                "thread_id":thread_id,
                "title":session["title"],
                "update_time":session["update_time"]
            })

    return sessions


#查看历史聊天记录
@app.get("/redis_session/{thread_id}")
def get_redis_session(thread_id:str, current_user:dict = Depends(get_current_user)):

    return get_business_session(current_user["user_id"], thread_id)


#多轮对话
@app.post("/chat")
def chat(req:Chat_Request, request:Request, current_user:dict = Depends(get_current_user)):

    user_id = current_user["user_id"]
    thread_id = req.thread_id.strip()
    user_input = req.user_input.strip()

    if not thread_id or not user_input:
        raise HTTPException(status_code=400, detail="会话ID和消息不能为空")

    #先验证会话所属用户
    session = get_business_session(user_id, thread_id)

    #相同thread_id自动恢复历史State
    config = {"configurable":{"thread_id":thread_id}}

    result = request.app.state.graph.invoke(
        {"messages":[HumanMessage(content=user_input)]},
        config=config
    )

    show_chat = [
        {"type":m.type, "content":m.content}
        for m in result["messages"]
    ]

    #首次聊天使用问题作为会话标题
    if not session["chat_list"]:
        session["title"] = user_input[:20]

    session["chat_list"] = show_chat
    save_business_session(user_id, session)

    return session


#删除会话
@app.delete("/session/{thread_id}")
def delete_session(thread_id:str, request:Request, current_user:dict = Depends(get_current_user)):

    user_id = current_user["user_id"]
    get_business_session(user_id, thread_id)

    #删除DB0中的检查点
    request.app.state.checkpointer.delete_thread(thread_id)

    #删除DB1中的业务数据及会话索引
    with r.pipeline() as pipe:
        pipe.delete("business:{}:{}:session".format(user_id, thread_id))
        pipe.zrem("business:{}:sessions".format(user_id), thread_id)
        pipe.execute()

    return {"msg":"删除成功"}
