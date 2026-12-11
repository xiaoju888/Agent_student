import os
from datetime import datetime, timedelta, timezone

import jwt
import pymysql
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

load_dotenv()

# 1.数据库与JWT配置
MYSQL_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "database": "fastapi_auth_demo",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

SECRET_KEY = os.environ["JWT_SECRET_KEY"]
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_hash = PasswordHash.recommended()
dummy_hash = password_hash.hash("demo-dummy-password")
oauth2_schema = OAuth2PasswordBearer(tokenUrl="login")

app = FastAPI(title="MySQL权限控制演示")


# 2.写入演示账号和权限
def init_demo_data():
    users = [
        ("zhangsan", password_hash.hash("123456"), "user"),
        ("admin", password_hash.hash("admin888"), "admin"),
    ]

    with pymysql.connect(**MYSQL_CONFIG) as con:
        with con.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO users (username, hashed_password, role)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE id = id
                """,
                users,
            )
            cur.execute(
                """
                INSERT INTO permissions (code, name)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE name = name
                """,
                ("admin:profile", "查看管理页面"),
            )
            cur.execute(
                """
                INSERT INTO role_permissions (role, permission_code)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE role = role
                """,
                ("admin", "admin:profile"),
            )

        con.commit()


# 3.根据用户名查询用户
def get_user(username: str):
    sql = """
    SELECT username, hashed_password, role
    FROM users
    WHERE username = %s
    """

    with pymysql.connect(**MYSQL_CONFIG) as con:
        with con.cursor() as cur:
            cur.execute(sql, (username,))
            return cur.fetchone()


# 4.根据角色查询权限列表
def get_permissions(role: str):
    sql = """
    SELECT permission_code
    FROM role_permissions
    WHERE role = %s
    """

    with pymysql.connect(**MYSQL_CONFIG) as con:
        with con.cursor() as cur:
            cur.execute(sql, (role,))
            rows = cur.fetchall()

    return [row["permission_code"] for row in rows]


# 5.生成JWT访问令牌
def create_access_token(username: str):
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": username, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# 6.第一层依赖 校验登录身份
def get_current_user(token: str = Depends(oauth2_schema)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="令牌无效或已过期",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
    except InvalidTokenError:
        raise credentials_exception from None

    user = get_user(payload["sub"])
    if user is None:
        raise credentials_exception

    return user


# 7.第二层依赖 校验管理页面权限
def require_admin_profile(current_user=Depends(get_current_user)):
    permissions = get_permissions(current_user["role"])

    if "admin:profile" not in permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="缺少查看管理页面的权限",
        )

    return current_user


# 8.登录接口 接收表单并签发令牌
@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(form_data.username)

    # 账号不存在时也执行一次密码哈希校验
    stored_hash = user["hashed_password"] if user else dummy_hash
    password_ok = password_hash.verify(form_data.password, stored_hash)

    if user is None or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(user["username"])
    return {"access_token": access_token, "token_type": "bearer"}


# 9.个人页面 登录后即可访问
@app.get("/user/profile")
def user_profile(current_user=Depends(get_current_user)):
    return {
        "提示": "登录成功",
        "用户名": current_user["username"],
        "角色": current_user["role"],
    }


# 10.管理页面 需要对应权限
@app.get("/admin/profile")
def admin_profile(current_user=Depends(require_admin_profile)):
    return {
        "提示": "已通过管理页面权限校验",
        "用户名": current_user["username"],
    }