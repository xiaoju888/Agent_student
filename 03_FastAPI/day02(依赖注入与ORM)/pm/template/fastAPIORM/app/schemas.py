from typing import Optional

from pydantic import BaseModel

#定义新增请求模型 接收前端新增学生提交的json参数
class StudentCreate(BaseModel):
    student_no: str
    name: str
    major: Optional[str]=None

#定义响应模型
class StudentResponse(StudentCreate):
    id:int

    #内部配置类：
    class Config:
        orm_mode = True