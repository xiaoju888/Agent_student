from fastapi import FastAPI,Depends,HTTPException,Query,HTTPException,Request
from fastapi.responses import JSONResponse,HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession,create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select,func,desc,asc
from typing import Optional
import logging

from models import Base,Book
from schemas import BookCreate,BookUpdate


#1.日志基础配置：设置日志级别为INFO，INFO级别可以打印普通业务信息
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("__name__")

app = FastAPI(title="图书综合管理系统")

DATABASE_URL="sqlite+aiosqlite:///./book.db"

engine = create_async_engine(DATABASE_URL, echo=False)

AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

#实例化模版对象，指定模版文件夹名称，后面从这个文件夹找html文件
templates = Jinja2Templates(directory="templates")

#定义依赖函数 用来获取异步数据库会话
async def get_db() :
    async with AsyncSessionLocal() as session:
        yield session

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表初始化完成！！！！")

@app.exception_handler(HTTPException)
async def http_exception_handler(request,exc):
    return JSONResponse(
        status_code=exc.status_code,
    content={"code":exc.status_code,"msg":exc.detail,"data":None})

@app.get("/",response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request,"index.html")


#定义图书列表接口，支持分页、排序、关键词搜索
@app.get("/book/list")
async def book_list(
        db: AsyncSession = Depends(get_db),
        page:int=Query(1,ge=1,description="页码"),
        size:int=Query(10,ge=1,le=100,description="每页条数，最大100条"),
        sort_filed:str=Query("id",description="排序字段"),
        sort_desc:bool=Query(True,description="是否降序"),
        keyword:Optional[str]=Query(None,description="书名搜索")
):
    count_stmt = select(func.count(Book.id))
    if keyword:
        count_stmt = count_stmt.where(Book.title.like(f"%{keyword}%"))
    total = await db.scalar(count_stmt)


    allow_sort={"id","title","price","create_time"}

    if sort_filed not in allow_sort:
        sort_filed="id"
    col = getattr(Book, sort_filed)

    order = desc(col) if sort_desc else asc(col)

    offset = (page - 1) * size

    stmt = select(Book).order_by(order).offset(offset).limit(size)

    if keyword:
        stmt = stmt.where(Book.title.like(f"%{keyword}%"))
    res = await db.execute(stmt)

    rows = res.scalars().all()

    data=[]

    for r in rows:
        data.append({
            "id":r.id,
            "title":r.title,
            "author":r.author,
            "price":r.price,
            "create_time":str(r.create_time),
        })
    return {
        "code":200,
        "msg":"success",
        "data":{
            "page":page,
            "size":size,
            "total":total,
            "list":data,
        }
    }


#定义功能：
@app.post("/book/add")
async def book_add(
        book: BookCreate,
        db: AsyncSession = Depends(get_db)
):
    new_book = Book(title=book.title, author=book.author, price=book.price)
    db.add(new_book)
    await db.commit()
    await db.refresh(new_book)
    logger.info(f"新增图书：id={new_book.id}")
    return {"code":200,"msg":"新增成功！！1","data":new_book.id}

@app.get("/book/{book_id}")
async def book_get(
        book_id: int,
        db: AsyncSession = Depends(get_db)
):
    b = await db.get(Book, book_id)

    if not b:
        raise HTTPException(status_code=404,detail="图书不存在！！！")
    return {
        "code":200,
        "msg":"success",
        "data":{
            "id":b.id,
            "title":b.title,
            "author":b.author,
            "price":b.price,
            "create_time":str(b.create_time)
        }
    }

@app.put("/book/{book_id}")
async def book_update(
        book_id: int,
        body: BookUpdate,
        db: AsyncSession = Depends(get_db)
):
    b = await db.get(Book, book_id)
    if not b:
        raise HTTPException(status_code=404,detail="图书不存在")
    if body.title is not None:
        b.title=body.title
    if body.author is not None:
        b.author=body.author
    if body.price is not None:
        b.price=body.price
    await db.commit()
    return {"code":200,"msg":"修改成功！！！"}

@app.delete("/book/{book_id}")
async def book_delete(
        book_id:int,
        db: AsyncSession = Depends(get_db)
):
    b = await db.get(Book, book_id)
    if not b:
        raise HTTPException(status_code=404,detail="图书不存在！！！")
    await db.delete(b)
    await db.commit()
    logger.info(f"删除图书：id={book_id}")
    return {
        "code":200,"msg":"删除成功！！！",
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8000)