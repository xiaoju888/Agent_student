#消息占位符
from langchain_core.prompts import ChatPromptTemplate

template = ChatPromptTemplate.from_messages(
    [
        ("system", "你是一个助手！！！"),
        # placeholder 占位符消息 作用：在模版中预留一个位置，后续把整个消息列表插入、展开到这个地方
        ("placeholder", "{conversation}")
    ]
)

prompt = template.format_messages(
    conversation=[("human", "n你好！！！"), ("ai", "想让我帮你做点什么?"), ("human", "能帮我做个冰淇凌吗？"),
                  ("ai", "不能")])

print(prompt)