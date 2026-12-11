from dotenv import load_dotenv
from pathlib import Path
import os

# 获取项目根目录
project_path = Path(__file__).resolve().parent.parent

# 指定.env文件
env_path = project_path /"study"/ ".api_key_evn" / ".env"

# 检查文件是否存在
print("文件路径:", env_path)
print("文件存在:", env_path.is_file())

# 加载环境变量
result = load_dotenv(env_path, override=True)
print("加载结果:", result)

# 检查环境变量
print("API_KEY:", bool(os.getenv("DEEPSEEK_API_KEY")))
print("BASE_URL:", os.getenv("DEEPSEEK_BASE_URL"))