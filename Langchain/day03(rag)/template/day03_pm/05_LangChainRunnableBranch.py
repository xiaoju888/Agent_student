from langchain_core.runnables import RunnableBranch, RunnableLambda
from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model


#1.实例化大模型客户端对象
model = init_chat_model(model="deepseek-r1:7b", model_provider="ollama")

#2.定义提示词 专门助力不同的问题
#1.专门处理技术问题的
tech_prompt = ChatPromptTemplate.from_messages([("user", "你是技术专家，解答结束问题：{query}")])
#2.处理闲聊的
chat_prompt = ChatPromptTemplate.from_messages([("user", "你是聊天伙伴，轻松闲聊回复：{query}")])

#3.定义默认分支提示词
default_prompt = ChatPromptTemplate.from_messages([("user", "通用方式回答用户问题：{query}")])


#4.定义条件条件判断函数1：判断用户提问的是否是技术问题：
def is_tech_question(input_data):
    question = input_data["query"]
    tech_key=["代码","python","算法","大模型","开发"]
    return any(word in question for word in tech_key)

#4.1定义条件判断函数2：判断用户提问是否属于闲聊
def is_chat_talk(input_data):
    question = input_data["query"]
    chat_key=["你好","开心","聊聊","今天"]
    return any(word in question for word in chat_key)

#5.定义runablebranch条件分支链路
#格式(条件runnable,条件成立要执行的链),最后写默认链
branch_chain = RunnableBranch(
    # 1.把普通的函数包装成runablellambda 条件成立 执行提示词
    (RunnableLambda(is_tech_question), tech_prompt | model),
    (RunnableLambda(is_chat_talk), chat_prompt | model),
    default_prompt | model
)

#6.测试
res1 = branch_chain.invoke({"query": "python怎么写循环"})
print("技术分支输出：",res1.content)

res2 = branch_chain.invoke({"query": "你好，我们聊聊天吧"})
print("闲聊分支输出：",res2.content)

res3 = branch_chain.invoke({"query": "介绍一下郑州"})
print("默认分支输出：",res3.content)