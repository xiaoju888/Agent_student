from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model
import os


load_dotenv(verbose=True)

model = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))


#创建提示词模板：
chat_prompt = ChatPromptTemplate.from_messages(
    [("system", "你是一个语文学家，你可以按照任何词汇进行做事"), ("human", "{text}")])

#调用模板对象 invoke方法 填充变量
prompt_value = chat_prompt.invoke({"text", "请按照张三这个名字，编写一首7言古诗"})

output = model.invoke(prompt_value)
print(output)