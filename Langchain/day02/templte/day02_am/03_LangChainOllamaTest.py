# #1.从langchain_ollama库中 导入 chatollama聊天模型类
# from langchain_ollama import ChatOllama
#
# #创建ollama大模型实例
# ollama_llm = ChatOllama(model="deepseek-r1:7b", base_url="http://localhost:11434")
#
# #定义发给大模型的提示词
# messages="请以秋天为题作一首诗！！"
#
# resp = ollama_llm.invoke(messages)
#
# print(resp.content)

print("===============方式2：使用langchain.chat_model 模块 调用ollama")
from langchain.chat_models import init_chat_model

ollama_llm = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")

#定义提示词
quesstion="讲一个笑话给我听！"

result = ollama_llm.invoke(quesstion)

print(result.content)