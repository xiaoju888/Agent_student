from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate


template = ChatPromptTemplate(
    [("system", "你是一个数学老师，你的名字是：{name}"), ("human", "数学题：；1+1等于？"), ("ai", "{data}"),
     ("human", "user_input")])

prompt = template.invoke({"name": "张老师", "data": "2", "user_input": "行"})

print(prompt)

messages=[
    SystemMessage(content="......"),
    HumanMessage(content=""),
]