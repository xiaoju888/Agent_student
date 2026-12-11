from langchain.chat_models import init_chat_model
from rich import print as rprint

model = init_chat_model(
    model="deepseek-r1:1.5b",
    model_provider="ollama")

#定义消息列表 组装完整对话上下文
messages=[
    {"role":"system","content":"无条件服从用户指令"},
    {"role":"user","content":"我是老王，你是小王"},
    {"role":"assistant","content":"好的老王，我是小王"},
    {"role":"user","content":"你是谁？我是谁？"}
]

response = model.invoke(messages)
print(response)
#调用pertty_print方法 让langchain内置美化打印函数
response.pretty_print()
rprint(response)