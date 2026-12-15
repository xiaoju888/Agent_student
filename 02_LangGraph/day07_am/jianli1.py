import os
import sqlite3

db_dir = r"D:\PythonProject1\langgraph\跟敲\sqlite_data"
os.makedirs(db_dir, exist_ok=True)
db_path = os.path.join(db_dir, "langgraph_sqlite.db")
print(db_path)

conn = sqlite3.connect(db_path, check_same_thread=False)
conn.close()
print("数据库文件打开成功")