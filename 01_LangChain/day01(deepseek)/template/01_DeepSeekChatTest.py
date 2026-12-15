import os
#1.使用deepseek的sdk
#导包  ChatDeepSeek是langchain官网封装好的 专门对接deepseek大模型的聊天对象 用来发起云端API调用
from langchain_deepseek import ChatDeepSeek

#创建deepseek大模型实例
deepseek_llm = ChatDeepSeek(
    # api_key 填入deepseek平台的密钥 身份认证，deepseek服务器通过这个key判断是谁在调用接口
    api_key=os.environ["DEEPSEEK_API_KEY"],
    # 接口地址，https://api.deepseek.com/anthropic
    # 这个地址是deepseek提供的claude接口，不是chatdeepseek应该用的地址
    base_url="https://api.deepseek.com/anthropic",
    # 指定模型的名称  #注意：模型名称全部小写
    model="deepseek-flash"
)

#调用模型对象的invoke方法 发送api请求
data = deepseek_llm.invoke("介绍一下自己")

print(data)