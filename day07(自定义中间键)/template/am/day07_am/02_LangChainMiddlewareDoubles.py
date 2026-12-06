import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import PIIMiddleware,SummarizationMiddleware
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool


#1.定义文档查询工具
@tool
def query_doc(keyword:str)->str:
    """查询文档内容"""
    return f"查询：{keyword} 文档完成，文档内容正常！！！"

load_dotenv(verbose=True)

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#实例化多个中间件
pii_phone_mid = PIIMiddleware("phone", detector=r"1[3-9]\d{9}", strategy="mask", apply_to_input=True)

#对邮箱进行脱敏
pii_email_mid = PIIMiddleware("email", detector=r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}", strategy="redact",
                               apply_to_input=True)

summary_mid = SummarizationMiddleware(model=llm, trigger=("tokens", 300), keep=("messages", 4))


#定义中间件的执行顺序
middleware_list = [pii_phone_mid, pii_email_mid, summary_mid]

agent = create_agent(model=llm, tools=[query_doc], middleware=middleware_list, )


if __name__ == '__main__':

    truns=[
        "帮我查询AI文档，我的手机号吧：17694810705，邮箱zhangsan@163.com，我想学习LangChain中间件",
        "想了解脱敏、摘要、人工再换，还要学习多个中间键的执行顺序，",
        "再展开讲讲摘要中间件的触发条件，另外我的备用手机号是：13800138000，有事打这个",
        "最后把多个中间件的执行顺序总结成三句话"
    ]
    history=[]
    #循环遍历每一轮对话，
    for index,trun in enumerate(truns,1):
        print(f"============第：{index} 轮===============")
        print("用户输入：",trun)
        history.append({"role":"user","content":trun})
        res = agent.invoke({"messages": history})
        history = res["messages"]

        humans = [m for m in history if m.type == "human"]
        summaries = [m for m in humans if m.additional_kwargs.get("lc_source") == "summarization"]
        real_humans = [m for m in humans if m.additional_kwargs.get("lc_source") != "summarization"]

        if real_humans:
            print("脱敏后入库的用户消息：",real_humans[-1].content)
        else:
            print("本轮用户消息已经被摘要中间件压缩进摘要，原文已不再消息列表里，摘要开头：",
                  str(summaries[-1].content)[:60].replace("\n"," "),"..."
                  )
            print(f"当前消息条数：{len(history)} 估算token：{summary_mid.token_counter(history)}")
            print(f"其中摘要消息：{len(summaries)} 条")

            print("最终回答：",history[-1].content)