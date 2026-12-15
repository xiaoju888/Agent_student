from langchain.chat_models import init_chat_model
import os
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv


#创建大模型对象
llm = init_chat_model(
    model="deepseek-flash",
    model_provider="openai",
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com"
                      )

template = ChatPromptTemplate([{"role": "system", "content": "用中文简短描述图片的内容"},
                               {"role": "user", "content": [{"image_url": "{image_url}"}]}])

prompt = template.format_messages(
    image_url="https://pic1.zhimg.com/v2-78c090f082acb7fae88d63e92455a359_r.jpg?source=2c26e567")

resp = llm.invoke(prompt)

print(resp)