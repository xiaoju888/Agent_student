from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain_core.tools import tool
from dotenv import load_dotenv
import os
from langchain.agents.middleware import TodoListMiddleware

# 1. 加载env环境
load_dotenv()

# 2. 初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2,
)

#定义相关工具模拟
@tool
def search_info(keyword:str)->str:
    """搜索相关资料信息"""
    return "搜索结果为:{0} 查询完毕！".format(keyword)

@tool
def generate_report(content:str)->str:
    """根据搜集的内容生成总结报告"""
    return "最终生成的报告为：{0}".format(content)


#创办代办任务清单中间件实例
todo_middleware = TodoListMiddleware()

#创建agent
agent = create_agent(
    model = llm_ai,
    tools = [search_info,generate_report],
    middleware = [todo_middleware]
)

if __name__ == '__main__':
    task = "先搜索langchain的中间件相关资料，然后整理步骤，最后生成一份简单的学习报告！！！"
    print("用户任务", task)
    response = agent.invoke({
        "messages":[{
            "role":"user",
            "content":task
        }]
    })

    print("============代办清单变动=====")

    for msg in response["messages"]:
        for call in getattr(msg,"tool_calls",None) or []:
            if call["name"] == "write_toods":
                for todo in call["args"]["todos"]:
                    print("{}{}".format(todo["status",todo["content"]]))

    print("=========打印给用户返回的内容=============")
    print(response["messages"][-1].content)