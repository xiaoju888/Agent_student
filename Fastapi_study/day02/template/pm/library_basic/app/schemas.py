from pydantic import BaseModel, ConfigDict, Field


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    author: str = Field(min_length=1, max_length=100)
    stock: int = Field(ge=0, le=2147483647)


class BookResponse(BookCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
