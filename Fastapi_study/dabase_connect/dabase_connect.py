from typing import Annotated, Any
from datetime import datetime
from pydantic import BaseModel, Field
from sqlalchemy import Integer, String, DateTime,select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from fastapi import Depends, FastAPI
from contextlib import asynccontextmanager


#1.定义数据库字符集
DATABASE_URL = "mysql+aiomysql://root:123456@localhost:3306/mysql_demo?charset=utf8mb4"

#定义引擎，即数据库池管理器
async_engine = create_async_engine(DATABASE_URL, pool_pre_ping = True)

#创建会话工厂
AsyncSessionLocal = async_sessionmaker(bind= async_engine)

#创建基础base模型
class Base(DeclarativeBase):
    create_time : Mapped[datetime] = mapped_column(DateTime, default = datetime.now)
    update_time : Mapped[datetime] = mapped_column(DateTime, default = datetime.now, onupdate = datetime.now)

#创建用户表
class User(Base):
    username : Mapped[str] = mapped_column(String(100), unique = True)
    age : Mapped[int] = mapped_column(Integer)
    password : Mapped[str] = mapped_column(String(200))


#创建其数据库初始化
async def init_db()->None :
    async with async_engine.begin() as connect:
        await connect.run_sync(Base.metadata.create_all)


#创建管理=数据库
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield 
    await async_engine.dispose()


#创建数据库会话依赖
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


#创建请求模型
class UserInfo(BaseModel):
    username : str = Field(min_length=2)
    age : int  = Field(ge=18, le=60)


#创建app应用
app = FastAPI(title="测试fasta", lifespan = lifespan)

#创建其接口定义
@app.get("/user/all/")
def get_user_all(db: Annotated[AsyncSession, Depends(get_db)]) -> dict[str, Any]:
    #使用sql语句查询全部用户
    sql  = select(User)
    #执行sql语句
    user = await db.execute(sql)
    return {
        "msg" : "查询完成"
    }
