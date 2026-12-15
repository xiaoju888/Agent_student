from pydantic_settings import BaseSettings
from dotenv import load_dotenv
import os

#1.执行load_denv 读取当前目录下的env文件 把里面的配置他家到环境变量中
load_dotenv()

class Settings(BaseSettings):
    DATABASE_URL:str = os.getenv("DATABASE_URL")

#实例化配置独享
settings = Settings()
