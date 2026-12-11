import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import TodoListMiddleware
from langchain.agents.middleware.pii import PIIMatch
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

@tool
def search_info(keyword:str)->str:
    """搜索相关资料信息"""
    return f"搜索结果：{keyword} 的基础资料已经查询完成！！！"
@tool
def generate_report(content:str)->str:
    """根据手机的内容生成总结报告"""
    return f"报告生成完毕，基于收集的信息，生成最终的报告：{content}"

load_dotenv(verbose=True)

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))


#创建待办任务清单中间件实例
todo_middleware = TodoListMiddleware()

#创建agent
agent = create_agent(model=llm, tools=[search_info, generate_report], middleware=[todo_middleware])


if __name__ == '__main__':
    task="先搜索langChain中间件的相关资料，然后整理步骤，最后生成一份简短的学习报告！！！"
    print("用户任务：",task)
    res = agent.invoke({"messages": [{"role": "user", "content": task}]})
    print("==========待办清单变动======")
    for msg in res["messages"]:
        for call in getattr(msg,"tool_calls",None) or []:
            if call["name"]=="write_todos":
                for todo in call["args"]["todos"]:
                    #todo / in_pogerss completed
                    print(f"  {todo["status"]}, {todo["content"]}")
    print("============打印给用户返回的内容================")
    print(res["messages"][-1].content)