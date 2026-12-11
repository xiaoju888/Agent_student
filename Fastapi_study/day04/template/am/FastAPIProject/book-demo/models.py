from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, FLOAT, DateTime, Float
from datetime import datetime

Base = declarative_base()


#定义book类
class Book(Base):
    __tablename__ = "book"
    id = Column(Integer, primary_key=True,index=True)
    title = Column(String,nullable=False)
    author = Column(String,nullable=True)
    price = Column(Float,nullable=True)
    create_time = Column(DateTime,default=datetime.now)
