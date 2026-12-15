# FastAPI 图书馆管理系统

使用 FastAPI、SQLAlchemy 和 MySQL 管理图书。一本书有编号、书名、作者和库存。

## 启动步骤

1. 启动 MySQL，在 MySQL 客户端执行本目录的 `init.sql`，创建 `library_db` 数据库。应用首次启动会创建 `books` 表。
2. 在 VS Code 中打开本目录，在 PowerShell 执行以下命令。

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

3. 打开 `.env`，填写 MySQL 用户名和密码。密码含有 `#` 或首尾空格时，在配置中用引号包住密码。
4. 启动服务。

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn main:app --reload
   ```

5. 打开 [Swagger 接口文档](http://127.0.0.1:8000/docs)。

## 三层分工

| 文件 | 负责内容 |
| --- | --- |
| `app/routers/book.py` | 路由层接收 HTTP 参数，调用业务函数，组装响应 |
| `app/services/book.py` | 业务层执行查询、增删改和事务提交 |
| `app/models.py` | 模型层定义 MySQL 表和字段 |
| `app/schemas.py` | 定义请求校验和响应结构 |
| `app/database.py` | 统一注入数据库会话，结束后自动关闭 |
| `app/responses.py` | 统一生成包含服务器时间的响应 |
| `main.py` | 注册路由和异常处理，启动时建表 |

`db: Session = Depends(get_db)` 会让 FastAPI 执行 `get_db()`，并把会话传给路由。路由再把同一个会话传给业务层。

## 接口与示例

| 操作 | 接口 |
| --- | --- |
| 新增 | `POST /books` |
| 列表 | `GET /books` |
| 详情 | `GET /books/{book_id}` |
| 修改 | `PUT /books/{book_id}` |
| 删除 | `DELETE /books/{book_id}` |

在 Swagger 中对 `POST /books` 点击 Try it out，提交：

```json
{"title":"Python 入门","author":"张三","stock":10}
```

假设数据库返回编号 1，响应形如：

```json
{
  "server_time": "2026-12-08T19:30:00+08:00",
  "message": "新增成功",
  "data": {"id":1,"title":"Python 入门","author":"张三","stock":10}
}
```

用返回的编号查详情，再用 PUT 提交完整的书名、作者和库存，将库存改为 8。最后用 DELETE 删除同一本书，删除成功返回 HTTP 200 和 `data: null`。再次查详情会返回 404，库存填负数会返回 422。成功和错误响应均带 `server_time`，时间使用服务器本地时区并附带时区偏移。
