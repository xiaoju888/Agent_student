#1.导包
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import Column, Integer, String, Float
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

#2.定义数据库的连接地址
DATABASE_URL="sqlite+aiosqlite:///./demo.db"
engine = create_async_engine(DATABASE_URL,echo=True)

#2.创建异步数据库引擎，负责和数据库建立连接，
engine = create_async_engine(DATABASE_URL, echo=True)

#3.创建异步会话工厂
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

#4.创建模型的基类
Base = declarative_base()


#使用异步上下文管理器
@asynccontextmanager
async def lifespan(app:FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="异步事务回滚演示", lifespan=lifespan)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer,primary_key=True)
    username = Column(String(100))


class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer,primary_key=True)
    user_id=Column(Integer)
    balance = Column(Float,default=0)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


#创建用户并且同步创建账户 演示数据库事务
@app.post("/user/create")
async def create_user_with_account(
     db:AsyncSession = Depends(get_db),
     trigger_error:bool=False
):
    try:
        # 1.构建新用户独享 放到会话缓存
        new_user = User(username="zhangsan")
        db.add(new_user)
        await db.flush()

        if trigger_error:
            raise Exception("模拟：新增账户的时候出错了！！！")
        new_account = Account(user_id=new_user.id, balance=100.0)
        db.add(new_account)

        await db.commit()
        return {"msg": "事务提交成功，1用户和账户都创建好了", "user_id": new_user.id}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400,detail=f"事务失败，已经回滚！！！{str(e)}")

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)