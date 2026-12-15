from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model
from langchain_core.output_parsers import StrOutputParser


#1.定义各个runnable几区组件
prompt = ChatPromptTemplate([("user", "请用简单的语言回答：{question}")])


#实例化大模型对象
model = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")

#创建字符串解析对象
parser = StrOutputParser()

#使用LCEL核心 使用 | 管道符号 拼接多个runable 结果 组装成完整链chain
chain = prompt | model | parser

res = chain.invoke({"question": "解释一下什么是runnable"})
print(res)

#支持链式调用
print("="*100)
batch_res = chain.batch([{"question": "什么是LCEL"}, {"question": "什么是chain"}])

for batch in batch_res:
    print(batch)

print("="*100)
for chunk in chain.stream({"question":"什么是大模型？"}):
    print(chunk,end="")