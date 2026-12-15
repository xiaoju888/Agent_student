from sqlalchemy import URL, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings


# 创建 MySQL 数据库引擎
database_url = URL.create(
    "mysql+pymysql",
    username=settings.MYSQL_USER,
    password=settings.MYSQL_PASSWORD,
    host=settings.MYSQL_HOST,
    port=settings.MYSQL_PORT,
    database=settings.MYSQL_DATABASE,
    query={"charset": "utf8mb4"},
)
engine = create_engine(database_url, pool_pre_ping=True)

# 创建会话工厂和模型基类
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


# 每次请求创建会话，请求结束后自动关闭
def get_db():
    with SessionLocal() as db:
        yield db
