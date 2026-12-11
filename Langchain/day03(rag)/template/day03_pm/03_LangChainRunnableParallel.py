from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model
from langchain_core.runnables import RunnableParallel

#1.实例化大模型对象
model = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")

#2.定义提示词模版：用于文本摘要任务
prompt_summary = ChatPromptTemplate.from_messages(["user", "对下面文本做摘要：{text}"])
prompt_keyword = ChatPromptTemplate.from_messages(["user", "请提取下面文本的关键词：{text}"])


#手动实例化 runnableparallel 并行链对象
parallel_chain = RunnableParallel(文本摘要=prompt_summary | model, 提取关键词=prompt_keyword | model)

#使用字典的方式
chains=   {"文本摘要": prompt_summary | model, "提取关键词": prompt_keyword | model}

result = parallel_chain.invoke({"text": "今天天气晴朗，我们还一起去公园爬山，欣赏美丽的风景！！！！"})


print(result)
print(result["文本摘要"].content)
print(result["提取关键词"].content)