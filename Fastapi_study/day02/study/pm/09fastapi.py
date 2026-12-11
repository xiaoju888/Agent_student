from fastapi import FastAPI, HTTPException, Header, Depends
from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session, Mapped, mapped_column
from pydantic import BaseModel
from typing import Annotated, Any


#定义相关的ORM数据映射表
#声明式基类 所有模型都继承与这个
class Base(DeclarativeBase):
    pass

class userdb(Base):
    __tablename__ = "users"

    id : Mapped[int] = mapped_column(primary_key = True)
    name : Mapped[str] = mapped_column(String(100))
    age : Mapped[int]

#数据库相关配置
#创建相关的sqlite的连接字符串
DATABASE_URL = "sqlite:///.test.db"

#创建引擎，数据库连接池管理器
engine = create_engine(DATABASE_URL, connect_args = {"check_same_thread":False})

#创建会话工厂
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


Base.metadata.create_all(bind=engine)

#定义用户参数
class UserInfo(BaseModel):
    name : str
    age : int


#创建会话依赖
def get_db():
    with SessionLocal() as db:
        yield db


app = FastAPI(title="orm测试学习")

#定义相关的增删查改接口
#定义查询全部用户接口
@app.get("/users/all")
def get_user_all(db:Annotated[Session,Depends(get_db)]):
    return db.query(userdb).all()

#先定义其查询接口，单条查询
@app.get("/users/{user_id}")
def get_user(user_id: int, db: Annotated[Session, Depends(get_db)]):
    #构建单条查询
    db_user = db.query(userdb).filter(userdb.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="用户不存在！！！")
    return db_user



#定义增加接口、
@app.post("/user/add")
def add_user(user_info:UserInfo, db:Annotated[Session, Depends(get_db)]):
    db_user = userdb(name=user_info.name, age = user_info.age)
    db.add(db_user)
    db.commit()
    db.refresh(db_user) #刷新数据库，生成数据id
    return db_user

#定义更新接口
@app.put("/user/update/{user_id}")
def update_user(user_id: int, user_info:UserInfo  ,db: Annotated[Session, Depends(get_db)]):
    #查询
    db_user = db.query(userdb).filter(userdb.id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="用户不存在！！！")
    #执行更新
    db_user.name = user_info.name
    db_user.age =  user_info.age
    #提交事务
    db.commit()
    db.refresh(db_user)
    return db_user

#定义删除
@app.delete("/user/del/{user_id}")
def del_user(user_id:int, db: Annotated[Session, Depends(get_db)])->dict[str,Any]:
    #查询
    db_user = db.query(userdb).filter(user_id == userdb.id).first()
    if not db_user:
        raise HTTPException(status_code = 404, detail = "用户不存在，无法删除")
    db.delete(db_user)
    db.commit() 
    return {"msg":"用户删除成功！！！"}


if __name__ == '__main__':
    import  uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)