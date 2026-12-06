from dotenv import load_dotenv
import os 
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage,SystemMessage
import httpx

load_dotenv()

llm_ai = ChatOpenAI(
    model = "deepseek-flash",
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    timeout = 30,
    max_retries = 2,
    http_client = httpx.Client(verify=False)
)

print("=========batch分批次调用==========")
msg_ai = [
    #任务一
    [
        SystemMessage(content="你是计算机小助手，回答简洁通俗易懂"),
        HumanMessage(content="解释一下docker的原理"),
    ],
    #任务二
    [
        SystemMessage(content="你是小学数学老师"),
        HumanMessage(content="解释一下高等数学的知识")
    ],
    #任务三
    [
        SystemMessage(content="你是语文课代表"),
        HumanMessage(content="背诵一下咏鹅，并解释其中的大体意思")
    ]
]

response_batch = llm_ai.batch(
    msg_ai,
    return_exceptions=True
)
#模拟任务二执行失败
response_batch[1] = TimeoutError("任务二网络请求超时")

#循环遍历，分批返回其任务结果
for index, result in enumerate(response_batch):
    if isinstance(result, Exception):
        print("任务{}执行失败，异常信息为{}".format(index+1, result))
    else:
        print("任务{}的输出结果为:".format(index+1))
        print("result.content:{}".format(result.content))
        print("============>>>")

#如果我有4个任务，其中1个任务 网络超时报错 会发生什么？
#整个batch调用直接抛出异常 全部失败
#工作中：如果需要容错，建议循环逐个invoke 自己捕获异常 避免一个任务失败会全部挂掉
#可以用batch自带的设置 return_exceptions=True 后，每个任务的结果会分别返回：成功的是 AIMessage，失败的是异常对象。


#batch里面的各个任务之间 会互相打扰上下文吗？
#不会，每个任务都是独立的消息列表 完全隔离