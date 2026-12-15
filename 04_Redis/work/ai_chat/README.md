# Redis + FastAPI AI聊天学习项目

## 启动
1. 启动本机 Redis（端口6379，DB0需要支持 JSON 和 Search）。
2. 在项目目录执行 python -m pip install -r requirements.txt。
3. 将 .env.example 复制为 .env，填写自己的大模型配置。用 python -c "import secrets; print(secrets.token_hex(32))" 生成 SECRET_KEY。
4. 执行 python -m uvicorn main:app --host 127.0.0.1 --port 8000。
5. 浏览器访问 http://127.0.0.1:8000/。
6. 模拟用户 zhangsan / 123456 或 lisi / 123456。

模型名称沿用原示例 deepseek-flash，若供应商实际提供的名称不同，修改 main.py 中 model 参数。

## 验收
- 未登录直接访问 /chat.html，应跳回登录页。
- 错误密码应返回401。
- 登录后新建会话，发送“我叫小天猫”，再次问“我叫什么名字”。
- 刷新网页、退出并重新登录，应加载最近会话；点击其他会话恢复历史。
- 使用另一个账号登录，不能查看或删除前一账号的会话。
- 删除会话后，它应从列表移除，检查点也应删除。

## 故障排查
- 页面无法访问：检查 uvicorn 日志、端口和文件目录。
- 登录失败：检查用户名密码及 JWT Cookie，浏览器 F12 的 Network / Application。
- Redis 启动异常：检查 redis-cli PING、JSON/Search 命令支持、DB0/DB1。
- 模型异常：检查模型名、API Key、BASE_URL、网络、限流及日志。
- 多轮记忆异常：检查 thread_id 是否相同及 DB0 检查点。
- 历史列表异常：检查 DB1 的业务 Key 与 ZSet。
- 删除异常：检查检查点删除及 DB1 事务是否成功。

## 学习版边界
模拟账号只供本地学习；正式部署需要真实用户数据库、HTTPS（secure=True）、CSRF 防护、登录限流、并发控制及跨数据库一致性处理。
JWT退出通过清除浏览器 Cookie 实现，已签发的 JWT 未主动撤销。
会话暂不自动过期，完整保存聊天记录，避免 DB0/DB1 TTL 不一致；生产环境应配置统一保留策略、日志脱敏与存储限额。
本项目使用最新支持 delete_thread 的 langgraph-checkpoint-redis；旧版本需要升级。
