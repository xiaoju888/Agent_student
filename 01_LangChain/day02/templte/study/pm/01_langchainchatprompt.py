from langchain_core.prompts import ChatPromptTemplate

#定义聊天模版对象
template = ChatPromptTemplate(
    [("system", "你是一个AI开发工程师，你的名字是{name}"), ("human", "你能帮我做什么？"), ("ai", "我能开发很多{thing}"),
     ("human", "{user_input}")])

prompt = template.format_messages(name="小智AI", thing="AI", user_input="行")
print(prompt)