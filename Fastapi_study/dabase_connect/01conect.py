
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy import DateTime, String, Integer, select
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException
from contextlib import asynccontextmanager
from typing import Annotated, Any
from pydantic import BaseModel


# 一、数据库连接部分

# 1. 定义数据库连接配置
DATABASE_URL = "mysql+aiomysql://root:123456@localhost:3306/mysql_demo?charset=utf8mb4"

# 创建异步引擎，管理数据库连接池
async_engine = create_async_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

# 创建异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False
)


# 2. 定义基础模型和用户模型
class Base(DeclarativeBase):
    create_time : Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now
    )

    update_time : Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now
    )


class User(Base):
    __tablename__ = "users"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    username : Mapped[str] = mapped_column(String(100), unique=True)
    age : Mapped[int] = mapped_column(Integer)


# 3. 初始化数据库表及生命周期管理
async def init_db() -> None:
    async with async_engine.begin() as connect:
        await connect.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def lifespan(app : FastAPI):
    # 应用启动时创建数据库表
    await init_db()

    yield

    # 应用关闭时释放数据库连接池
    await async_engine.dispose()


# 4. 定义数据库会话依赖
async def get_db():
    # 每次请求创建独立的数据库会话
    async with AsyncSessionLocal() as session:
        yield session


# 二、创建 FastAPI 应用

app = FastAPI(title="用户管理系统", lifespan=lifespan)


# 三、定义请求参数模型

class UserInfo(BaseModel):
    username : str
    age : int


# 四、实现用户增删查改


# 1. 新增用户
@app.post("/users", status_code=201)
async def add_user(
    user_info : UserInfo,
    db : Annotated[AsyncSession, Depends(get_db)]
):
    # 构建查询语句，检查用户名是否存在
    sql = select(User).where(User.username == user_info.username)
    result = await db.execute(sql)

    if result.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="用户名已存在")

    # 创建用户 ORM 对象
    user = User(
        username=user_info.username,
        age=user_info.age
    )

    # 将对象添加到会话
    db.add(user)

    # 提交数据库事务
    await db.commit()

    # 刷新对象，获取数据库生成的字段
    await db.refresh(user)

    return {
        "message": "新增成功",
        "data": user
    }


# 2. 查询单个用户
@app.get("/users/{user_id}")
async def get_user(
    user_id : int,
    db : Annotated[AsyncSession, Depends(get_db)]
):
    # 根据主键查询用户
    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="暂无该用户")

    return {
        "message": "查询成功",
        "data": user
    }


# 3. 查询所有用户
@app.get("/users")
async def get_users(
    db : Annotated[AsyncSession, Depends(get_db)]
):
    # 构建查询语句  
    sql = select(User)

    # 执行查询语句
    result = await db.execute(sql)

    # 提取所有用户 ORM 对象
    users = result.scalars().all()

    return {
        "message": "查询成功",
        "data": users
    }


# 4. 修改用户
@app.put("/users/{user_id}")
async def update_user(
    user_id : int,
    user_info : UserInfo,
    db : Annotated[AsyncSession, Depends(get_db)]
):
    # 根据主键查询用户
    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="暂无该用户")

    # 检查用户名是否被其他用户占用
    sql = select(User).where(
        User.username == user_info.username,
        User.id != user_id
    )

    result = await db.execute(sql)

    if result.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="用户名已存在")

    # 修改 ORM 对象属性
    user.username = user_info.username
    user.age = user_info.age

    # 提交修改
    await db.commit()
    await db.refresh(user)

    return {
        "message": "修改成功",
        "data": user
    }


# 5. 删除用户
@app.delete("/users/{user_id}")
async def delete_user(
    user_id : int,
    db : Annotated[AsyncSession, Depends(get_db)]
):
    # 根据主键查询用户
    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="暂无该用户")

    # 将对象标记为删除
    await db.delete(user)

    # 提交删除操作
    await db.commit()

    return {
        "message": "删除成功",
        "id": user_id
    }
