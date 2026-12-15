#1.导包
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Depends, Query
from lxml.html.builder import MAIN
from scripts.regsetup import description
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql.expression import select
from sqlalchemy.sql.functions import func

#2.定义数据库的连接地址
DATABASE_URL="sqlite+aiosqlite:///./demo.db"

#2.创建异步数据库引擎，负责和数据库建立连接，
engine = create_async_engine(DATABASE_URL, echo=True)

#3.创建异步会话工厂
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

#4.创建模型的基类
Base = declarative_base()


#定义数据表模型 映射数据库里面的表
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String)
    age = Column(Integer)
    create_time = Column(DateTime, default=datetime.now)

#定义获取数据库会话的依赖函数
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

#定义异步上下文管理器装饰器，定义应用生命周期函数
@asynccontextmanager
async def lifespan(app:FastAPI):
    #1.开启数据库事务连接
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    #再打开一个数据库会话 用来判断是否输入测试数据
    async with AsyncSessionLocal() as sess:
        #构造count统计语句 统计user表一共有多少条数据
        cnt = await sess.scalar(select(func.count(User.id)))
        if cnt==0:
            for i in range(1,61):
                sess.add(User(username=f"user{i}",age=10+i))
            await sess.commit()
    yield
    await engine.dispose()


app = FastAPI(title="异步分页排序演示", lifespan=lifespan)


#定义get接口 获取用户分页列表
@app.get("/user/list")
async def get_user_list(
    db:AsyncSession = Depends(get_db),
    page:int = Query(1, ge=1, description="页码，从1开始！！！"),
    size:int = Query(10, ge=1, description="每页条数"),
    sort_filed = Query("id", description="排序字段"),
    sort_desc:bool = Query(True, description="是否降序，True降序")
):
    MAX_SIZE=100
    if size>MAX_SIZE:
        size=MAX_SIZE
    #计算偏移量，前面跳过多少行，分页核心公式(页码-1)*每页数量
    offset = (page - 1) * size

    count_stmt = select(func.count(User.id))
    total = await db.scalar(count_stmt)

    if sort_desc:
        order_by = User.__table__.c[sort_filed].desc()
    else:
        order_by = User.__table__.c[sort_filed].asc()

    #拼接完整的sql语句 查询 user、指定排序、偏移量、限制返回行数
    stmt = select(User).order_by(order_by).offset(offset).limit(size)
    result = await db.execute(stmt)
    user_list = result.scalars().all()
    data=[]
    for u in user_list:
        data.append({
            "id":u.id,
            "username":u.username,
            "age":u.age,
            "create_time":u.create_time
        })
    return {
        "page":page,
        "size":size,
        "total":total,
        "list":data
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)