from langchain_core.messages import SystemMessage, HumanMessage

print("==================1.字符串参数")
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate

#1.创建提示词模板
chat_template = ChatPromptTemplate.from_messages(["hello，{name}!!!"])


#2.调用对象 传入值
messages = chat_template.invoke({"name": "张三AI"})

print(messages)


print("=================2.元组===================")
prompt2 = ChatPromptTemplate.from_messages([("system", "你的名字是：{role}"), ("human", "很高兴认识你！！！")])

print(prompt2.invoke({"role": "张三"}))

print("==============3.message 消息列表=================")
prompt3 = ChatPromptTemplate.from_messages(
    [{"role": "system", "content": "你的名字是：{role}"}, {"role": "human", "content": "很高兴认识你！！！"}])

print(prompt3.invoke({"role":"zhangsan"}))

print("================4.messagePromptTemplate==============")

system_message_prompt = SystemMessagePromptTemplate.from_template("你是一个{role}")

human_message_prompt = HumanMessagePromptTemplate.from_template("给出解释{concept}，用浅显易懂的语言")

chat_prompt = ChatPromptTemplate.from_messages([system_message_prompt, human_message_prompt])

formatted_messages = chat_prompt.invoke({"role": "物理学家", "concept": "摩擦力"})

print(formatted_messages)
print("==========================5.带参数的 baseChatPromptTemplate")

neste_promt_template1=(
    #1.创建模版：
    ChatPromptTemplate.from_messages(
    [("system","我是一个人工智能助手，我的名字是：{name}")]
))

neste_promt_template2=(
    #1.创建模版：
    ChatPromptTemplate.from_messages(
    [("human","很高兴认识你，我的问题是：{question}")]
))

#创建顶层总模版：
prompt_template=(
    ChatPromptTemplate.from_messages(
        [neste_promt_template1, neste_promt_template2]
    )
)

result = prompt_template.invoke({"name": "小智", "question": "你为什么这么帅！！！"})

print(result)

print("==========================5.不带参数的 baseChatPromptTemplate")

neste_promt_template1=(
    #1.创建模版：
    ChatPromptTemplate.from_messages(
    [("system","我是一个人工智能助手，我的名字是：zhangsan")]
))

neste_promt_template2=(
    #1.创建模版：
    ChatPromptTemplate.from_messages(
    [("human","很高兴认识你，我的问题是：很高兴认识你")]
))

#创建顶层总模版：
prompt_template=(
    ChatPromptTemplate.from_messages(
        [neste_promt_template1, neste_promt_template2]
    )
)

result2 = prompt_template.invoke({"name": "小智", "question": "你为什么这么帅！！！"})

print(result2)

print("========================综合使用===========================")
#1.创建固定的系统消息对象
system_msg = SystemMessage(content="你是一个AI工程师！！！")
#创建固定的用户对象 内容也写死
human_msg = HumanMessage(content="你好")

#创建系统消息模版
system_prompt=SystemMessagePromptTemplate.from_template("你是一个{role}")
user_prompt=HumanMessagePromptTemplate.from_template("{user_input}")

#创建一个嵌套置模板
nested_prompt = ChatPromptTemplate.from_messages(["system", "嵌套提示词"])

#构建顶层总模版
prompt = ChatPromptTemplate.from_messages([system_msg, human_msg, system_prompt, user_prompt, nested_prompt])


#使用invo传入参数
result3 = prompt.invoke({"role": "人工智能专家", "user_input": "介绍一下大模型的应用场景"})

print(result3)