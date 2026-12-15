from typing import Annotated, TypedDict
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import String, Integer, DateTime,select
from sqlalchemy.orm import  Mapped, mapped_column, DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from datetime import datetime
from pydantic import Field, BaseModel


#创建数据库连接字符集
DATABASE_URL = "mysql+aiomysql://root:123456@localhost:3306/mysql_demo?charset=utf8mb4"

#创建引擎数据池管理器
async_engine = create_async_engine(DATABASE_URL, pool_pre_ping = True)

#创建会话工厂
AsyncSessionLocal = async_sessionmaker(bind = async_engine, expire_on_commit= False)

#定义基础的模型
class Base(DeclarativeBase):
    create_time : Mapped[datetime] = mapped_column(DateTime, default = datetime.now)
    update_time : Mapped[datetime] = mapped_column(DateTime, default = datetime.now, onupdate= datetime.now)

#定义基础的用户结构表
class User(Base):
    __tablename__ = "用户表"
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    username : Mapped[str] = mapped_column(String(200), unique = True)
    age : Mapped[int] = mapped_column(Integer)


#数据库初始化，缺失的表自动创建启动时
async def init_db()->None:
    async with async_engine.begin() as connect:
        await connect.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def lifespan(app : FastAPI):
    await init_db()
    yield
    await async_engine.dispose()


#创建会话依赖
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session



#创建基础的用户响应结构
class UserInfo(BaseModel):
    username : str = Field(min_length=2, description  = "用户姓名，大于两个字")
    age : int = Field(ge = 18, le=60, description = "年龄，大于18岁，小于60岁")


# 创建app实例
app = FastAPI(title= "fastapi trian", lifespan= lifespan)

#创建相关的接口
@app.get("/user/all")
async def get_user_all(db: Annotated[AsyncSession, Depends(get_db)]):
    #返回全部用户
    sql = select(User)
    #执行sql语句
    result = await db.execute(sql)
    users = result.scalars().all()
    return {
        "msg":"查询完成",
        "data": users 
    }

@app.get("/user/{user_id}")
async def get_user(user_id: int , db: Annotated[AsyncSession, Depends(get_db)]):
    #查询单个用户，直接用db.get获取对应的id
    user = await db.get(User,user_id)
    #判断一下
    if user is None:
        raise HTTPException(status_code = 400, detail="用户不存在！！！")

    #返回对应的结果
    return {
        "msg" : "查询完成",
        "data" : user
    }


#定义相关的增加用户接口
@app.post("/add")
async def add_user(user_info : UserInfo, db : Annotated[AsyncSession, Depends(get_db)]):
    #增加用户，定义其数据结构传入其值
    user = User(username = user_info.username, age= user_info.age)
    #执行db.add进行添加到会话中暂存sql语句
    db.add(user)
    await db.commit()
    #刷新数据库，取出对应的值
    await db.refresh(user)

    #返回对应的结果
    return {
        "msg":"添加成功",
        "data":user
    }

#定义相关的修改接口
@app.put("/update/{user_id}")
async def update_user(user_id:int, user_info:UserInfo, db:Annotated[AsyncSession, Depends(get_db)]):
    #首先查询传入的用户是否存在
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在" )
    user.username = user_info.username
    user.age = user_info.age

    #提交事务
    await db.commit()
    #刷新数据库，取出对应的数据
    await db.refresh(user)
    #返回其值
    return {
        "msg" : "修改成功！",
        "data" : user
    }

#定义删除接口
@app.delete("/delete/{user_id}")
async def delete_user(user_id : int, db : Annotated[AsyncSession, Depends(get_db)]):
    #删除定义的用户
    #查询是否存在该用户
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=400, detail = "用户不存在")
    #用户存在执行相关的删除命令
    await db.delete(user)
    #天骄事务
    await db.commit()

    #直接返回其状态信， 删除不用refrash
    return {
        "msg" : '用户删除完成'
    }