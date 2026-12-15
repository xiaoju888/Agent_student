from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model
from langchain_core.output_parsers  import StrOutputParser
from langchain_core.runnables import RunnableSequence

prompt = ChatPromptTemplate([("user", "简单解释一下{concept}")])

model = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")

parser = StrOutputParser()

chain1 = prompt | model | parser
#方式2：手动创建对象 和上面效果一样
# chain2 = RunnableSequence(*[prompt, model, parser])
chain2 = RunnableSequence(prompt, model, parser)
print(f"chain1对象类型：{type(chain1)}")
print(f"chain2对象类型：{type(chain2)}")


res1 = chain1.invoke({"concept": "天空为什么是蓝色的？"})
print("管道符写法：",res1)
res2 = chain2.invoke({"concept": "先有鸡还是先有蛋？"})
print("手动实例化写法：",res2)