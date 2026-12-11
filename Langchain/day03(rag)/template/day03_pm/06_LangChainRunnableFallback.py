from langchain_core.runnables import RunnableLambda
from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
import os

load_dotenv(verbose=True)
#定义主模型
model = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")


#2.定义备用降级模型 主链路报错失败的时候 自动切换过来兜底
fallback_model = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                             base_url=os.getenv("DEEPSEEK_BASE_URL"))


#3.定义一个会主动抛出异常的函数 模拟主链路故障
def error_func(input_Text):
    raise Exception("主链路调用发生故障！！！")

#4.组装主业务链
main_chain = RunnableLambda(error_func) | model

#调用with_fallbacks 配置故障降级 回退机制
chain_with_fallback = main_chain.with_fallbacks([fallback_model])

#调用整条带降级保护的链
result = chain_with_fallback.invoke("解释一下什么是爱情")
print("最终输出结果：")
print(result.content)