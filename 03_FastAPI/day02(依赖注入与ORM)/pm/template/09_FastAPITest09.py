"""
需求:fastapi + sqlalchemy orm 用户CRUD 案例
    1.搭建基于sqlite文件数据库的用户管理后端 服务
    2.自动创建user表,字段....
    3.实现用户5个基础接口：
        1.post：/users/ 新增用户：前端传name、age参数自动校验
        2.get /users/{user_id}：根据用户id查询单条用户 找不到报错404
        3.get /users/ 查询所有用户列表
        4.put /users/{user_id} 根据id 修改用户的信息
        5.delete /users/{user_id} 根据id删除用户
    4.使用sqlalchemy ORM操作数据库，不写原生sql
    5.使用fast依赖注入管理数据库session 每次请求拿到独立会话请求结束自动关闭链接
"""

from fastapi import FastAPI,Depends,HTTPException
from sqlalchemy import create_engine, Column, Insert, String, Integer
from sqlalchemy.orm import sessionmaker,declarative_base,Session
from pydantic import BaseModel


#1.数据库配置
#数据库连接地址
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
#创建数据库引擎
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})

#创建会话工厂 ：用来生成数据库会话session、autocommit 关闭自动提交 
SeesionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

#生成ORM模型基类 所有数据表模型都要继承这个base
Base = declarative_base()


#ORM数据库模型 对应user表
class DBUser(Base):
    #指定这个模型映射到数据库里面的表名
    __tablename__ = "users"
    #主键ID
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    age = Column(Integer)

# 3根据上面继承base的orm模型 自动在数据库里创建数据表，表不存在 才创建 不会覆盖已有的表
Base.metadata.create_all(bind=engine)

#pydantic 校验入参 接收前端新增、修改用户的参数
class UserCreate(BaseModel):
    name:str
    age:int

#获取数据库会话依赖函数，FastAPI标准db依赖
def get_db():
    db = SeesionLocal()
    try:
        yield db
    finally:
        db.close()


#创建FastAPI实例
app = FastAPI(title="ORM入门演示")

#新增用户接口
@app.post("/users/")
def create_user(user:UserCreate,db:Session=Depends(get_db)):
    #把校验完成的pydantic入参对象 转换ORM实体对象
    db_user= DBUser(name=user.name, age=user.age)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

#查询单个用户接口
@app.get("/users/{user_id}")
def get_user(user_id:int,db:Session=Depends(get_db)):
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在！！！！")
    return user

#查询所有用户接口
@app.get("/users")
def get_all_users(db:Session=Depends(get_db)):
    #查询users表所有数据 返回列表
    return db.query(DBUser).all()

#修改用户的结构 put用于全量更新资源
@app.put("/users/{user_id}")
def update_user(user_id:int,user:UserCreate,db:Session=Depends(get_db)):
    #构造查询：根据传入user_id 去users表中查询这条记录
    db_user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404,detail="用户不存在！！！")
    db_user.name = user.name
    db_user.age = user.age
    db.commit()
    db.refresh(db_user)
    return db_user

#删除用户接口
@app.delete("/users/{user_id}")
def delete_user(user_id:int,db:Session=Depends(get_db)):
    db_user = db.query(DBUser).filter(DBUser.id == user_id).first()
    #判断结果为空，说明该id对应的用户不存在
    if not db_user:
        raise HTTPException(status_code=404,detail="用户不存在！！！！")
    db.delete(db_user)
    db.commit()
    return {"msg":"删除成功！！！！"}

if __name__ == '__main__':
    import  uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)