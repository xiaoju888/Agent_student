import redis

#创建redis客户端的连接对象 用来和本地redis服务建立通信
r = redis.Redis(
    host="127.0.0.1",
    port=6379,
    # 选择0号数据库 默认提供16个库
    db=0,
    password="123456",
    # 开启自动解码 redis 默认返回字节，开启之后 直接返回字符串 不用手动解码
    decode_responses=True
)


#1.使用set命令 新增/修改字符串
r.set(name="user:100:name",value="张三")
res = r.get(name="user:100:name")

print(res)

#再次调用set 同一个key 重复set 会覆盖旧的值 这是修改操作
r.set(name="user:100:name",value="小红")
res = r.get(name="user:100:name")
print(res)

#删除命令
r.delete("user:100:name")
res = r.get(name="user:100:name")
print(res)

r.lpush("chat:sess001:messages","用户发的消息")
#读取这列表范围内的数据
print(r.lrange(name="chat:sess001:messages",start=0,end=-1))