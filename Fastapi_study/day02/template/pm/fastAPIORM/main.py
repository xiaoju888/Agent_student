from fastapi import FastAPI
from app.database import engine
from app import models
from app.routers import student



#根据所有ORM模型自动创建数据表
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="分层：学生管理系统")

#挂在学生路由刀片app
app.include_router(student.router)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)