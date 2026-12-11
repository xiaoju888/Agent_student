from datetime import timedelta, datetime
from fastapi import FastAPI,HTTPException,status, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContext


#1.JWT签名密钥
SECRET_KEY = "demo-secret-key-2026"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_schema = OAuth2PasswordBearer(tokenUrl="login")

app = FastAPI(title="依赖实现权限控制演示")

fake_user_db={
    #普通用户账号
    "zhangsan":{
        "username":"zhangsan",
        "hashed_password":pwd_context.hash("123456"),
        "role":"user"
    },
    "admin":{
        "username":"admin",
        "hashed_password":pwd_context.hash("admin888"),
        "role":"admin"
    }
}

#密码校验函数 对比明文密码与哈希值 返回布尔结果
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

#用户查询函数 根据用户名从用户库查找用户
def get_user(db,username:str):
    if username in db:
        return db[username]
    return None

#令牌生成函数 ：创建JWT访问令牌
def create_access_token(data:dict,expires_delta:timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp":expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

#第一层依赖 登录身份校验
async def get_current_user(token:str=Depends(oauth2_schema)):
    credentials_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token无效或者已经过期！！！",
                                   headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username:str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user(fake_user_db, username=username)
    if user is None:
        raise credentials_exception
    return user

#第二层依赖 管理员权限校验
async def get_current_admin(current_user=Depends(get_current_user)):
    if current_user["role"]!="admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="权限不足，需要管理员身份！！！")
    return current_user

#登录接口 接收账号密码表单 访问访问令牌
@app.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(fake_user_db, form_data.username)

    if not user or not verify_password(form_data.password,user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="用户名或者密码错误！！！")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user["username"]}, expires_delta=access_token_expires)

    return {"access_token":access_token,"token_type":"bearer"}

#普通用户接口 只需要登录 普通用户和管理员都可以访问
@app.get("/user/profile")
async def user_profile(current_user=Depends(get_current_user)):
    return {
        "提示":"登录成功，任何人登录都可以查看！！！",
        "用户名":current_user["username"],
        "角色":current_user["role"],
    }

#定义管理员专属接口 必须同时满足登录+管理员角色
@app.get("/admin/profile")
async def admin_profile(admin_user=Depends(get_current_admin)):
    return {
        "提示":"管理员专属页面",
        "管理员账号":admin_user["username"]
    }
"""
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ6aGFuZ3NhbiIsImV4cCI6MTc5NjgwNTUzNn0.wFNiTnyo_2hKZy4DzdE-inGVQ_vh16aFKtmbQVKd2kY",
  "token_type": "bearer"
}

{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImV4cCI6MTc5NjgwNTYxMH0.byKjmZgFGrhBEPEnwNuwAtVSxla5RGl2E_4KGKQyEj8",
  "token_type": "bearer"
}
"""

if __name__ == '__main__':

    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

"""
拓展作业：
    角色权限校验要做的复杂一点，不只是简单判断字符串，可以从数据库查询用户的权限列表，判断用户有没有某个接口的操作权限
    
    
    

"""