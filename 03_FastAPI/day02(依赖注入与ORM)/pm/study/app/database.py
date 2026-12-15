from sqlalchemy import URL, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

#创建mysql的引擎
database_url = URL.create(
    "mysql+pymysql",
    username = settings.MYSQL_USER,
    password = settings.MYSQL_PASSWORD,
    host = settings.MYSQL_HOST,
    port = settings.MYSQL_PORT,
    database = settings.MYSQL_DATABASE,
    query = {"charset":"utf8mb4"},
)

#创建引擎，数据库连接池管理器
engine = create_engine(database_url)

#创建会话，处理事务
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

Base = declarative_base()

#创建会话依赖，请求结束后啊自动关闭
def get_db():
    with SessionLocal() as db:
        yield db


