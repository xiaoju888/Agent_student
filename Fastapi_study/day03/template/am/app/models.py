#数据库模型
from sqlalchemy import Column,Integer,String
from app.database import Base

#定义User的ORM模型类 映射数据库里面的users类
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(16),unique=True)
    phone = Column(String(16))
    password = Column(String(64))