from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException,Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContent


#定义硬编码签名名药
SECURITY_KEY = "132RE13414"
#2.定义jwt签名算法
algorithm = "HS256"
#3.访问令牌有效期，
ACCESS_TOKEN_EXSPIRE_MINUTES = 30

# 4.创建密码加密上下文
pwd_content = CryptContent(schemes = ["bcrypt"])

#5.创建令牌承载器
auth