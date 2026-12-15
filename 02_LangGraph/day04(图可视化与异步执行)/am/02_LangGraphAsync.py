"""
langgraph异步开发的完整规范流程
1.定义节点：使用async def 书写异步节点，内部网络请求、大模型调用也要使用对应的异步SDK
2.正常搭建图结构：添加节点、添加边、条件分支、搭建方式和同步的写法一致
3.在异步主函数内部，使用await graph.ainvoke 单次后运行工作流
#4.如果需要一次性运行多条工作流实现并发，把多个ainvoke 放进 gather统一调度
"""

import asyncio
import time
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END

#1.定义状态IO
class IOState(TypedDict):
    results: Annotated[list,lambda x,y:x+y]
    task_count:int

#2.模拟API异步函数
async def api_call(task_id:int,delay:float=1.0)->str:

    print(f"开始执行API 调用：{task_id}")
    await asyncio.sleep(delay)
    result = f"API调用：{task_id} 的结果"
    print("完成API调用：",task_id)
    return result

#定义异步工作流节点
async def io_taks_1(state:IOState)->dict:
    result = await api_call(1, 1.0)
    return {"results":[result]}
async def io_taks_2(state:IOState)->dict:
    result = await api_call(2, 1.5)
    return {"results":[result]}
async def io_taks_3(state:IOState)->dict:
    result = await api_call(3, 0.8)
    return {"results":[result]}
async def io_taks_4(state:IOState)->dict:
    result = await api_call(4, 1.2)
    return {"results":[result]}

def summary_node(state:IOState)->dict:
    print("=====所有任务已经完成！！！！")
    print(f"总共执行了：{state['task_count']} 个任务！！！")
    print(f"收集到：{len(state['results'])} 个结果！！！！")
    for i,result in enumerate(state['results'],1):
        print(f"  {i} ,  {result}")

    return {"results":state['results']+["所有任务已经完成！！！！！"]}

#定义同步版本函数 和异步对照
def sync_version():

    print("====同步执行版本====")
    start_time = time.time()
    results=[]
    delays=[1.0,1.5,0.8,1.2]

    for i ,delay in enumerate(delays,1):
        print(f"====开始执行同步任务：{i}====")
        time.sleep(delay)
        result=f"同步任务：{i} 的结果！！！"
        results.append(result)
        print("完成同步任务！！！！")
    end_time = time.time() - start_time
    print(f"同步执行总耗时：{end_time:.2f} 秒")
    return results

#异步版本用于性能对比
async def async_version():
    print("====异步版本====")
    start_time = time.time()
    tasks=[
        api_call(1,1.0)
        ,api_call(2,1.5)
        ,api_call(3,0.8)
        ,api_call(4,1.2)
    ]

    #并发调度所有协程 等待全部完成
    results = await asyncio.gather(*tasks)
    end_time = time.time() - start_time
    print(f"异步执行总耗时：{end_time:.2f}")
    return results

def build_async_graph():

    builder = StateGraph(IOState)

    builder.add_node("io_task_1",io_taks_1)
    builder.add_node("io_task_2",io_taks_2)
    builder.add_node("io_task_3",io_taks_3)
    builder.add_node("io_task_4",io_taks_4)
    builder.add_node("summary",summary_node)

    #START同时启动四个任务节点 并发启动
    builder.add_edge(START,"io_task_1")
    builder.add_edge(START,"io_task_2")
    builder.add_edge(START,"io_task_3")
    builder.add_edge(START,"io_task_4")

    builder.add_edge("io_task_1","summary")
    builder.add_edge("io_task_2","summary")
    builder.add_edge("io_task_3","summary")
    builder.add_edge("io_task_4","summary")

    builder.add_edge("summary",END)

    return builder.compile()

# async def main():
    # print("LangGraph异步并发IO任务演示：")
    # print("="*150)
    # sync_results = sync_version()
    #
    # async_results = await async_version()
    #
    # print("展示异步工作流版本=======")
    # start_time = time.time()
    #
    # graph = build_async_graph()
    #
    # result = await graph.ainvoke({"result": [], "task_count": 4})
    #
    # end_time = time.time() - start_time
    #
    # print(f"langGraph异步工作流总耗时：{end_time:.2f}")

def main():
    print("========开始执行同步任务=---------")
    sync_result = sync_version()
    start_time = time.time()
    graph = build_async_graph()
    result = graph.invoke({"result": [], "task_count": 4})
    end_time = time.time() - start_time
    print(f"同步工作流总耗时：{end_time:.2f}")

if __name__ == '__main__':
    # asyncio.run(main())
    main()

"""
屏障汇聚机制：
多条边指向同一个节点：
    等待全部上游节点执行完毕才执行当前节点
    不是，任意一条完整就执行
    
三种方案的选择：
简单并发：asyncio.gather()
复杂流程：有分支、条件判断、多阶段任务-->langgraph
CPU密集计算：异步不生效，改用多进程，异步只适合IO密集(网络请求、数据库、文件读写)
"""