from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app import models,schemas


#创建学生模块子路由
router = APIRouter(prefix="/students", tags=["学生管理"], )

#新增学生接口  post 绑定响应模型 自动格式化返回数据
@router.post("/",response_model=schemas.StudentResponse)
def create_student(student:schemas.StudentCreate,db:Session = Depends(get_db)):
    db_student = models.Student(**student.model_dump())
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student


#根据学号查询学生接口
@router.get("/{stu_no}",response_model=schemas.StudentResponse)
def get_student(stu_no:int,db:Session = Depends(get_db)):
    stu = db.query(models.Student).filter(models.Student.student_no == stu_no).first()
    if not stu:
        raise HTTPException(status_code=404, detail="学生不存在！！！")
    return stu

#修改学生接口put
@router.put("/{stu_no}",response_model=schemas.StudentResponse)
def update_student(stu_no:str,student:schemas.StudentCreate,db:Session = Depends(get_db)):
    stu = db.query(models.Student).filter(models.Student.student_no == stu_no).first()
    if not stu:
        raise HTTPException(status_code=404,detail="学生不存在！！！！")
    stu.name = student.name
    stu.major = student.major
    db.commit()
    db.refresh(stu)
    return stu


#删除学生接口 delete
@router.delete("/{stu_no}")
def delete_student(stu_no:str,db:Session = Depends(get_db)):
    stu = db.query(models.Student).filter(models.Student.student_no == stu_no).first()
    if not stu:
        raise HTTPException(status_code=404,detail="学生不存在！！！！")
    db.delete(stu)
    db.commit()
    return {"msg":"删除成功！！！"}