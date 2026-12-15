import redis
import json
import time

# 1. 创建 Redis 客户端对象
# decode_responses=True 确保返回的是字符串(str)而不是字节(bytes)
r = redis.Redis(host="127.0.0.1", port=6379, db=0, password="123456", decode_responses=True)

# 定义会话编号和过期时间
SEVEN_DAY = 7 * 24 * 60 * 60  # 修正变量名拼写 SEVENT -> SEVEN
session_id = "sess_001"
user_id = "u_1001"

# 按照规范拼接两个 key
info_key = f"session:info:{session_id}"
msg_key = f"session:msg:{session_id}"

# 2. 使用 hset 写入 hash 结构，一次性写入多个字段
r.hset(info_key, mapping={
    "session_id": session_id,
    "user_id": user_id,
    "title": "学习redis会话",
    "create_time": str(time.time()),
    "last_active": str(time.time()),
})

# 给这个 hash key 设置 7 天过期时间
r.expire(info_key, SEVEN_DAY)

# 3. 准备一条消息：用户提问
msg1 = json.dumps({"role": "user", "content": "什么是会话？", "time": str(time.time())})
r.rpush(msg_key, msg1)
r.expire(msg_key, SEVEN_DAY)

# 4. 新增第二条消息：助手回复
msg2 = json.dumps({"role": "assistant", "content": "会话就是一次连续对话", "time": str(time.time())})
r.rpush(msg_key, msg2)

# 更新最后活跃时间
r.hset(info_key, "last_active", str(time.time()))
r.expire(info_key, SEVEN_DAY)
r.expire(msg_key, SEVEN_DAY)

# --- 修复核心部分开始 ---

# 获取所有消息 (返回的是 list[str])
raw_messages = r.lrange(msg_key, 0, -1)

print("=== 原始 JSON 字符串列表 ===")
print(raw_messages)
print("\n=== 格式化后的内容输出 ===")

# 遍历并解析每一条消息
for raw_msg in raw_messages:
    try:
        # 将 JSON 字符串解析为 Python 字典
        msg_dict = json.loads(raw_msg)

        # 提取角色和内容
        role = msg_dict.get("role", "unknown")
        content = msg_dict.get("content", "")

        # 美观打印
        if role == "user":
            print(f"[用户]: {content}")
        elif role == "assistant":
            print(f"[助手]: {content}")
        else:
            print(f"[{role}]: {content}")

    except json.JSONDecodeError:
        print(f"解析失败: {raw_msg}")

# --- 修复核心部分结束 ---
