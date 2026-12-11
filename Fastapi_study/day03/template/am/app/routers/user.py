#路由层
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app import models, shcemas

#创建用户模块子路由实例
router = APIRouter(prefix="/users", tags=["用户管理"], )

#新增用户接口 绑定响应模型，自动脱敏返回字段
@router.post("/",response_model=shcemas.UserResponse)
async def create_user(user:shcemas.UserCreate,db:AsyncSession=Depends(get_db)):
    #异步查询，判断传入的用户在数据库里面是否已经存在
    result = await db.execute(select(models.User).where(models.User.username == user.username))
    ##最多拿一条匹配的数据 找不到 返回none
    exist_user = result.scalar_one_or_none()
    if exist_user:
        raise HTTPException(status_code=400,detail="用户名已经存在！！！！")
    db_user = models.User(**user.model_dump())
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


#根据用户ID查询单条用户
@router.get("/{user_id}",response_model=shcemas.UserResponse)
async def get_user(user_id:int,db:AsyncSession=Depends(get_db)):
    #异步查询，判断传入的用户在数据库里面是否已经存在
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    ##最多拿一条匹配的数据 找不到 返回none
    exist_user = result.scalar_one_or_none()
    if not exist_user:
        raise HTTPException(status_code=404, detail="用户不存在！！！！")
    return exist_user

#查询全部用户列表
@router.get("/",response_model=list[shcemas.UserResponse])
async def get_all_users(db:AsyncSession=Depends(get_db)):
    result = await db.execute(select(models.User))
    return result.scalars().all()

#修改用户全量接口
@router.put("/{user_id}",response_model=shcemas.UserResponse)
async def update_user(user_id:int,user:shcemas.UserCreate,db:AsyncSession=Depends(get_db)):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    ##最多拿一条匹配的数据 找不到 返回none
    exist_user = result.scalar_one_or_none()
    if not exist_user:
        raise HTTPException(status_code=404, detail="用户不存在！！！！")
    exist_user.username = user.username
    exist_user.phone = user.phone
    exist_user.password = user.password

    await db.commit()
    await db.refresh(exist_user)
    return exist_user

#删除：
@router.delete("/{user_id}")
async def delete_user(user_id:int,db:AsyncSession=Depends(get_db)):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    ##最多拿一条匹配的数据 找不到 返回none
    exist_user = result.scalar_one_or_none()
    if not exist_user:
        raise HTTPException(status_code=404, detail="用户不存在！！！！")
    await db.delete(exist_user)
    await db.commit()
    return {"msg":"删除成功！！！"}
