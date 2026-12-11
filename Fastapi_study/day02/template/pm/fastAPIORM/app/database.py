from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

#1.创建数据库引擎
engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})

#2.创建会话工厂 专门用来生成数据会话
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

#3.声明ORM模型的基类，后续所有数据表模型都继承这个base
Base = declarative_base()

#4.依赖函数：获取数据库会话
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()