from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import Column, Integer, String, Float
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

#定义数据库字符集
DATABASE_URL = "sqlite+aiosqlite:///./demo.db"

#创建引擎，数据库连接池管理器
engine = create_async_engine(DATABASE_URL)

#创建会话工厂，实现事务执行
AsyncSessionLocal = sessionmaker(bind = engine, autoflush= False, autocommit = False, class_=AsyncSession)

#创建数据库表模型的基类
Base = declarative_base()

#使用过异步上下文管理器
@asynccontextmanager
async def lifespan(app : FastAPI):
    async with engine.begin() as connect:
        await connect.run_sync(Base.metadata.create_all)

    yield
    await engine.dispose()


app = FastAPI(title= "异步事务回滚", lifespan=lifespan)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key = True)
    username = Column(String(100))

class Account(Base):
    __tablename__ = "account"
    id = Column(Integer, primary_key=True)
    userr_id = Column(Integer)
    balance = Column(Float, default=0)

#创建会话依赖
async def get_db():
    async with AsyncSessionLocal() as db:
        yield db

#创建用户并且同步创建账号， 演示数据库事务
@app.post("/user/create")
async def create_user_with_account(db: Annotated[AsyncSession, Depends(get_db)]):
    try :
        new_user = User(user_name = "zhangsan")
        db.add(new_user)
        await db.flush() #会话转换为sql，执行sql拿到对应的id
        new_account = Account(user_id = new_user.id, balance=100)
        db.add(new_account)

        await db.commit()
        return {"msg":"事务提交成功，用户和账户都已创建完毕"}

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail="事务失败，回滚完成{}".format(e))


