# from passlib.context import CryptContext
#
# #创建一个密码上下文的对象
# pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
#
#
# #2.定义函数 专门用来生成密码哈希，注册用户的时候调用
# def get_password_hash(plain_password:str):
#     return pwd_context.hash(plain_password)
#
# #3.定义函数：专门用来校验密码是否匹配，登录的时候调用
# def verfy_password(plain_password:str,hashed_password:str):
#     return pwd_context.verify(plain_password, hashed_password)
#
# if __name__ == '__main__':
#     raw_pwd="123456"
#     hash_pwd = get_password_hash(raw_pwd)
#     print("原始密码：",hash_pwd)
#     print("存入数据库的哈希值：",hash_pwd)
#
#     #模拟场景1：用户输入的密码是正确的
#     check1 = verfy_password("123456", hash_pwd)
#     print("输入正确密码，校验结果：",check1)
#     check2 = verfy_password("zhangsan123", hash_pwd)
#     print("输入错误密码，校验结果：",check2)


#################把它放到FastAPI注册+登录的场景中，和前面的鉴权串起来
from fastapi import FastAPI,Depends,HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from passlib.context import CryptContext


#1.创建密码上下文对象
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

#2.创建fastsapi服务实例 设置接口文档标题为密码哈希演示
app = FastAPI(title="密码哈希演示")
#模拟数据库
fake_db={}

#3.定义函数 专门生成密码哈希
def get_password_hash(plain_password:str):
    return pwd_context.hash(plain_password)

#4.定义函数：用来校验登录密码是否匹配
def verify_password(plain_password:str,hashed_password:str):
    return pwd_context.verify(plain_password, hashed_password)
#5.定义注册接口
@app.post("/register")
def register(username:str,password:str):
    if username in fake_db:
        raise HTTPException(status_code=400,detail="用户名已存在！！！")
    hash_pwd = get_password_hash(password)
    fake_db[username] = hash_pwd
    return {"msg":"注册成功，密码哈希已保存！！！","username":username}

#6.定义登录接口
@app.post("/login")
def login (form_data: OAuth2PasswordRequestForm = Depends()):
    username = form_data.username
    input_pwd = form_data.password
    if username not in fake_db:
        raise HTTPException(status_code=400,detail="用户名不存在！！！")
    db_hash = fake_db[username]

    if not verify_password(input_pwd, db_hash):
        raise HTTPException(status_code=400,detail="密码错误！！！")
    return {"msg":"密码校验通过，可以继续下发JWT TOKEN"}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)