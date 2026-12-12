from sqlalchemy import String, Integer, DateTime, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from typing import Annotated, Any
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Depends
from datetime import datetime
from contextlib import asynccontextmanager


#创建数据库连接字符串
DATABASE_URL = "mysql+aiomysql://root:123456@localhost:3306/mysql_demo?charset=utf8mb4"

#创建数据库引擎，即连接池管理器
async_engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)

#创建会话工厂
AsyncSessionLocal = async_sessionmaker(bind=async_engine, expire_on_commit=False)


#创建数据库表基类
class Base(DeclarativeBase):
    create_time : Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    update_time : Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


#创建用户表
class User(Base):
    __tablename__ = "用户表"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    name : Mapped[str] = mapped_column(String(100))
    age : Mapped[int] = mapped_column(Integer)


#数据库初始化
async def init_db() -> None:
    async with async_engine.begin() as connect:
        await connect.run_sync(Base.metadata.create_all)


#创建生命周期管理
@asynccontextmanager
async def lifespan(app : FastAPI):
    await init_db()

    yield

    await async_engine.dispose()


#创建会话依赖
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


#创建基础的请求模型
class UserInfo(BaseModel):
    name : str = Field(min_length=2, max_length=100, description="用户姓名")
    age : int = Field(ge=18, le=60, description="年龄")


#创建FastAPI应用
app = FastAPI(title="异步数据库CRUD", lifespan=lifespan)


#查询全部用户
@app.get("/user/all")
async def get_user_all(db : Annotated[AsyncSession, Depends(get_db)]) -> dict[str, Any]:
    #定义查询语句
    sql = select(User)

    #执行查询语句
    result = await db.execute(sql)

    #获取全部用户对象
    users = result.scalars().all()

    return {
        "msg" : "查询成功",
        "data" : users
    }


#查询单个用户
@app.get("/user/{user_id}/")
async def get_user(user_id : int, db : Annotated[AsyncSession, Depends(get_db)]) -> dict[str, Any]:
    #根据主键查询用户
    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    return {
        "msg" : "数据查询完成",
        "data" : user
    }


#添加新用户
@app.post("/add/", status_code=201)
async def add_user(user_info : UserInfo, db : Annotated[AsyncSession, Depends(get_db)]) -> dict[str, Any]:
    #查询姓名是否重复
    sql = select(User).where(User.name == user_info.name)
    result = await db.execute(sql)

    if result.scalars().first() is not None:
        raise HTTPException(status_code=409, detail="该用户已存在")

    #创建用户对象
    user = User(name=user_info.name, age=user_info.age)

    #添加到会话
    db.add(user)

    #提交事务
    await db.commit()

    #刷新用户对象
    await db.refresh(user)

    return {
        "msg" : "添加用户成功",
        "data" : user
    }


#更新用户
@app.put("/update/")
async def update_user(user_info : UserInfo, user_id : int, db : Annotated[AsyncSession, Depends(get_db)]) -> dict[str, Any]:
    #查询用户是否存在
    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    #查询其他用户是否使用该姓名
    sql = select(User).where(
        User.name == user_info.name,
        User.id != user_id
    )

    result = await db.execute(sql)

    if result.scalars().first() is not None:
        raise HTTPException(status_code=409, detail="该用户已存在")

    #修改用户信息
    user.name = user_info.name
    user.age = user_info.age

    #提交事务
    await db.commit()

    #刷新用户对象
    await db.refresh(user)

    return {
        "msg" : "用户修改成功",
        "data" : user
    }


#删除用户
@app.delete("/del/")
async def del_user(user_id : int, db : Annotated[AsyncSession, Depends(get_db)]) -> dict[str, Any]:
    #根据主键查询用户
    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    #删除用户
    await db.delete(user)

    #提交事务
    await db.commit()

    return {
        "msg" : "用户删除完成",
        "data" : user
    }