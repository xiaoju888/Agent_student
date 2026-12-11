#1.导包
from datetime import timedelta, datetime
from fastapi import FastAPI,HTTPException,status, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContext

#2.编写代码
#1.定义JWT签名密钥
SECRET_KEY="this-is-my-secret-key-just-for-demo-123456"
#2.JWT签名算法
ALGORITHM="HS256"
#3.访问令牌有效期，演示设置30分钟
ACCESS_TOKEN_EXPIRE_MINUTES=30

#4.创建密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

#5.创建令牌承载器
oauth2_schema = OAuth2PasswordBearer(tokenUrl="login")

app = FastAPI(title="JWT登录演示")

#模拟用户数据库
fake_users_db={
    "zhangsan":{
        "username":"zhangsan",
        "hashed_password":pwd_context.hash("123456")
    }
}

#定义工具函数 校验明文密码和哈希密码 是否匹配
def verify_password(plain_password,hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

#定义工具函数：模拟用户名从用户库中查找用户
def get_user(db,username:str):
    if username in db:
        return db[username]
    return None


#定义工具函数：生成JWT访问令牌
def create_access_token(data:dict,expires_delta:timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow()+expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    #把过期的时间字段加入载荷字典
    to_encode.update({"exp":expire})
    encoded_jwt = jwt.encode(to_encode,SECRET_KEY,algorithm=ALGORITHM)
    return encoded_jwt

#定义依赖注入函数：解析令牌 获取当前登录的用户 所有需要登录的接口都可以依赖这个函数
async def get_current_user(token:str=Depends(oauth2_schema)):
    credentials_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无法验证身份",
                                   headers={"WWW-Authenticate": "Bearer"})

    try:
        #解析JWT令牌 校验签名和过期时间
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        #从载荷中取出sub字段
        username:str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    #用解析出的用户名去数据库查询用户信息
    user = get_user(fake_users_db, username=username)
    if user is None:
        raise credentials_exception
    return user

#定义登录接口 接收账号密码 返回访问的令牌
@app.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(fake_users_db, form_data.username)
    if not user or not verify_password(form_data.password,user["hashed_password"]):
        raise HTTPException(status_code=400,detail="用户名或者密码错误！！！")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    #生成访问令牌
    access_token = create_access_token(data={"sub": user["username"]}, expires_delta=access_token_expires)

    return {"access_token":access_token,"token_type":"bearer"}

#定义受保护接口 必须携带有效JWT令牌才能访问 获取当前登录用户信息
@app.get("/user/info")
async def read_user_info(currnet_user=Depends(get_current_user)):
    return {"msg":"认证成功！！！","username":currnet_user["username"]}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

"""
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ6aGFuZ3NhbiIsImV4cCI6MTc5NjgwNDE0MH0.90zXKnco9DxzQ6zsPzBJzbk9mb685U37ncRZ8STniBk",
  "token_type": "bearer"
}
"""