import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

load_dotenv()

chat = ChatOpenAI(
    # 设置参数
    # 1.基础连接参数：
    model="deepseek-flash",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),

    # 2.生成器效果参数：
    # 1.设置幻觉 取值范围是0-2之间 数值越小 越严谨
    temperature=0.5,
    # 2.核采样 取值0-1之间
    top_p=0.8,
    # 限制模型上输出最长的token数量
    max_completion_tokens=500,
    # n 一次性生成几条回答
    n=1,
    # 随机种子
    seed=8888,

    # 3.网络请求控制参数：
    timeout=30,
    max_retries=2,
    # 是否开启流式输出 false 一次性拿到完整的结果 true 逐字分片返回
    streaming=False,

    # 4.高级惩罚 停机参数：
    # 频率惩罚 -2~-2之间 正值则抑制模型重复词语 减少回答啰嗦重复
    frequency_penalty=0.0,
    # 存在惩罚 -2-2之间 正值鼓励模型输出更多的新内容，负值回答会聚焦主题
    presence_penalty=0.0,
    # stop 停止词列表
    stop=None
)

#调用大模型
print("=========开始调用大模型==============")
#注意：langchain要求传入消息对象 不能直接传 原生字典
messages=[
    HumanMessage(content="请说一个简单的笑话！！！")
]

resp = chat.invoke(messages)

print(resp.content)

#统计token消耗
print(resp.response_metadata.get("token_usage"))