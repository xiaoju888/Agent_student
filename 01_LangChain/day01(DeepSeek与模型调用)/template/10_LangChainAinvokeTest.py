import asyncio
from dotenv import load_dotenv
import os
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage,HumanMessage,AIMessage
import time


load_dotenv()

llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"))

#演示异步入库
async def async_llm_demo():
    print("====异步 ainvoke 单此调用===")
    start_time = time.time()
    resp = await llm.ainvoke([HumanMessage("解释一下什么是异步调用")])
    print("输出：",resp.content)
    end_time = time.time()
    print("ainvoke耗时：",end_time - start_time)

    #2.批量调用：batch
    start_time2 = time.time()
    batch_msg=[
        [HumanMessage("什么是太阳")],
        [HumanMessage("agent是什么？")],
        [HumanMessage("langchain的作用？")]
    ]
    resp_list = await llm.abatch(batch_msg)
    for i,res in enumerate(resp_list):
        print(f"问题：{i+1}  {res.content}")

    end_time2 = time.time()
    print("ainvoke耗时：", end_time2 - start_time2)

    #stram 异步流式输出 网页聊天最常用
    print("===========异步Stream流式打字机效果")
    start_time3 = time.time()
    print("输出：",end="")
    async for chunk in llm.astream([HumanMessage("写一段简短的春日文案！！！")]):
        print(chunk.content,end="",flush=True)

    end_time3=time.time()
    print("耗时：",end_time3 - start_time3)



if __name__ == '__main__':
    asyncio.run(async_llm_demo())