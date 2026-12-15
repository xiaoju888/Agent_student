#1.导包
import os
#openai的客户端
from openai import OpenAI
#获取导入对象
from dotenv import load_dotenv

#不带参数 默认读取当前文件夹下的.env文件
load_dotenv()
#创建客户端对象
client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"), base_url=os.getenv("DEEPSEEK_BASE_URL"))

#发起对望不全请求
completion = client.chat.completions.create(
    model="deepseek-flash",
    # role：代表用户的提问 content：是用户输入的问题
    messages=[{"role": "user", "content": "说一下今天帅气的人是谁？"}]
)

#将结果打印到控制台
#completion.choices 是ai返回的回答列表 [0] 代表取第一条回答  最后是ai输出的文本
print(completion.choices[0].message.content)