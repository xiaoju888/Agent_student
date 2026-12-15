#数据底座
from pathlib import Path

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker

#1.定义异步sqlite连接地址（基于文件位置生成绝对路径，避免工作目录不同导致连到别的库）
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = f"sqlite+aiosqlite:///{(BASE_DIR / 'user_test.db').as_posix()}"
#2.创建异步数据库引擎，异步引擎底层是非阻塞IO 适配fastapi的async异步接口
engine = create_async_engine(DATABASE_URL)
#3.创建异步会话工厂：专门用来生产asyncsession异步会话
AsyncSessionLocal = sessionmaker(engine,class_=AsyncSession, expire_on_commit=False)

#4.声明ORM模型基类，所有数据表模型都继承这个base
Base = declarative_base()

#异步建表函数：异步模式不能直接同步调用Base.metadata.create_all 必须套run_sync
async def create_tables():
    #开启一个数据库连接上下文
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
#异步数据库会话依赖函数 fastapi异步接口专用依赖
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session