from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.responses import response_data
from app.services import book as service


router = APIRouter(prefix="/books", tags=["图书管理"])


@router.post("", status_code=201)
def create_book(book: schemas.BookCreate, db: Session = Depends(get_db)):
    db_book = service.create_book(db, book)
    return response_data(schemas.BookResponse.model_validate(db_book), "新增成功")


@router.get("")
def list_books(db: Session = Depends(get_db)):
    books = service.list_books(db)
    data = [schemas.BookResponse.model_validate(book) for book in books]
    return response_data(data)


@router.get("/{book_id}")
def get_book(book_id: int, db: Session = Depends(get_db)):
    db_book = service.get_book(db, book_id)
    return response_data(schemas.BookResponse.model_validate(db_book))


@router.put("/{book_id}")
def update_book(book_id: int, book: schemas.BookCreate, db: Session = Depends(get_db)):
    db_book = service.update_book(db, book_id, book)
    return response_data(schemas.BookResponse.model_validate(db_book), "修改成功")


@router.delete("/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    service.delete_book(db, book_id)
    return response_data(message="删除成功")
