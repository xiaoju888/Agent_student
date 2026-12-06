from cyclopts.help.formatters import plain
from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model
from langchain_core.runnables import RunnableLambda


#实例化大模型对象
model = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")


#定义普通的pyhton函数 做自定义业务数据处理
def my_data_proces(input_info):
    user_input = input_info["question"]
    clean_text = user_input.strip()
    #自定义处理逻辑，
    final_text = f"用户提问：{clean_text}"
    print(f"RunnableLamble处理完成：{final_text}")
    return {"query":final_text}


#使用runnablelambda包装普通函数 把普通python函数 变成runnable对象
lambda_run = RunnableLambda(my_data_proces)

prompt = ChatPromptTemplate.from_messages([("user", "针对下面内容做回答：{query}")])


chain=lambda_run | prompt | model
result = chain.invoke({"question": "   介绍一下大模型runnable组件   "})
print(result.content)