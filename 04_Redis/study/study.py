from typing import Annotated, Any, TypedDict
from datetime import datetime
from sqlalchemy import DateTime, Integer,String, select
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel , Field


#定义数据库字符集
DATABASE_URL = "mysql+aiomysql://root:123456@localhost:3306/mysql_demo?charset=utf8mb4"

#创建数据库引擎，即数据池管理器
async_engine = create_async_engine(DATABASE_URL,pool_pre_ping = True)

#创建相关的会话工厂
AsyncSessionLocal = async_sessionmaker(bind = async_engine, expire_on_commit = False)

#创建数据库表基础模型
class Base(DeclarativeBase):
    create_time : Mapped[datetime] = mapped_column(DateTime, default= datetime.now)
    update_time : Mapped[datetime] = mapped_column(DateTime, default = datetime.now, onupdate = datetime.now)

#创建用户模型
class User(Base):
    __tablename__ = "用户表"
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    name : Mapped[str]  = mapped_column(String(200), unique= True)
    age : Mapped[int] =  mapped_column(Integer)

#启动引擎 数据库初始化，创建缺失的表
async def init_db()->None:
    async with async_engine.begin() as connect:
        await connect.run_sync(Base.metadata.create_all)

@asynccontextmanager
async def lifespan(app : FastAPI):
    await init_db()
    yield
    await async_engine.dispose()


#创建数据库会话依赖
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


#创建前端请求模型
class UserInfo(BaseModel):
    name : str = Field(min_length = 2, description="用户姓名，大于2个字")
    age : int = Field(ge = 18, le = 60 ,description = "用户年龄， 大于18小于60岁")


#创建fastapi实例
app = FastAPI(title="test", lifespan= lifespan)



#创建相关的接口
@app.get("/user/all")
async def get_user_all(db : Annotated[AsyncSession, Depends(get_db)]):
    sql = select(User)
    result = await db.execute(sql)
    users = result.scalars().all()
    return {
        "msg" : "查询完成",
        "data" : users
    }


@app.get("/user/{user_id}")
async def get_user(user_id : int, db:Annotated[AsyncSession, Depends(get_db)]):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=400, detail="用户不存在")
    return {
        'msg' : "查询完成",
        "data" : user
    }


@app.post("/add")
async def add_user(user_info : UserInfo, db : Annotated[AsyncSession, Depends(get_db)]):
    user = User(name = user_info.name, age = user_info.age)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {
        "msg":"添加成功",
        "data" : user
    }


@app.put("/update")
async def uspdate_user(user_id:int,user_info : UserInfo, db:Annotated[AsyncSession, Depends(get_db)]):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=400, detail="用户不存在")

    user.name = user_info.name
    user.age = user_info.age
    await db.commit()
    await db.refresh(user)
    return {
        "msg" : "修改成功",
        "data":user
    }

@app.delete("/del/{user_id}")
async def del_user(user_id : int , db: Annotated[AsyncSession, Depends(get_db)]):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=400, detail="用户不存在")

    await db.delete(user)
    await db.commit()

    return {
        "msg" : "删除成功"
    }