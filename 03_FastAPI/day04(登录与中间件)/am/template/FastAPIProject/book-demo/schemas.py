from pydantic import BaseModel, Field
from typing import Optional

class BookCreate(BaseModel):
    title:str=Field(min_length=1,max_length=100,description="书名")
    author:Optional[str]=Field(None,max_length=50)
    price:float=Field(gt=0,description="价格必须大于0")

class BookUpdate(BaseModel):
    title:Optional[str]=Field(None,min_length=1,max_length=100)
    author:Optional[str]=None
    price:Optional[float]=Field(None,gt=0)