
from app.database import  Base
from sqlalchemy import Column, Integer, String

class Student(Base):
    __tablename__ = "student"
    id=Column(Integer, primary_key=True,index=True)
    student_no=Column(String(20),unique=True,nullable=False,index=True)
    name=Column(String(20),nullable=False)
    major=Column(String(20))