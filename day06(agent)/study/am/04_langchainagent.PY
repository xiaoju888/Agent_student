from langchain_core.messages import ToolMessage,HumanMessage
from langchain_core.tools import tool
from dotenv import load_dotenv
import os
from langchain.chat_models import init_chat_model
from langchain_tavily import TavilySearch
from langchain.agents import create_agent


load_dotenv()

#初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2
)

#定义搜索工具
search =  TavilySearch(
    #设置一次最多返回多少调网页结果
    max_result = 5,
    tavily_api_key = "tvly-31dCqz-nFzrzsHy8mzBSI6txaJwxduYMVwx3FmqrWCO8nf8fH"
)

#把工具放到列表里
tools = [search]

#创建高层封装Agent对象
agent = create_agent(
    model = llm_ai,
    tools = tools,
    system_prompt = "你是以为ai助手，需要调用对应的工具帮助用户"
)

response = agent.invoke({"messages":[HumanMessage(content="帮我查询郑州的天气")]})
print(response.content)