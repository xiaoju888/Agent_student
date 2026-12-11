from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.database import Base, engine
from app.responses import response_data
from app.routers.book import router


# 启动时创建图书表
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()


app = FastAPI(title="图书馆管理系统", lifespan=lifespan)
app.include_router(router)


def error_response(status_code, message, headers=None):
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(response_data(message=message)),
        headers=headers,
    )


@app.exception_handler(HTTPException)
async def http_error(request, exc: HTTPException):
    return error_response(exc.status_code, exc.detail, exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc: RequestValidationError):
    return error_response(422, "请求参数校验失败")


@app.exception_handler(Exception)
async def server_error(request, exc: Exception):
    return error_response(500, "服务器内部错误")
