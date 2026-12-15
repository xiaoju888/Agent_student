from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import create_tables
from app.routers import user
import app.models  # noqa: F401  确保建表前注册 ORM 模型


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield


app = FastAPI(title="用户Demo", lifespan=lifespan)


app.include_router(user.router)


@app.get("/")
async def index():
    return {"message": "Hello World"}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
