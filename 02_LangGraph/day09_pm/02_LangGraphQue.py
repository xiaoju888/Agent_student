import time
import random

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import task, entrypoint
from langgraph.graph import StateGraph
from typing_extensions import TypedDict

print("==============错误版本=-===================")
#1.定义全局通用的工作流状态
class WorkState(TypedDict):
    current_ts:int
    rand_num:int
    branch_result:str


checkpointer = InMemorySaver()
#定义函数 采用 传统的StateGraph写法 非确定性操作直接写在节点内部
def bad_branch_node(state:WorkState):
    print("===执行错误节点==========")
    #非确定性：获取当前时间戳
    now_ts = int(time.time())
    r_num = random.randint(0, 10)
    num = r_num
    print(f"本次拿到的时间戳：{now_ts} ，随机数：{num}")
    #根据随机数做分支判断：
    if num >5:
        branch="走A分支，随机数大于5"
    else:
        branch="走B分支，随机数小于5"

    #把本次拿到的时间戳写入状态中
    state['current_ts'] = now_ts
    state["rand_num"]=r_num
    state["branch_result"]=branch
    print(f"错误节点本次分支决策：{branch}")
    return state

print("==============正确的版本===================")
#定义task 函数
@task
def get_uncertain_data():
    print("======执行task任务：获取不确定数据============")
    now_ts = int(time.time())
    r_num = random.randint(0, 10)
    return {"ts":now_ts,"rand":r_num}


#2.定义entrypoint装饰器：函数式API的工作流入口
@entrypoint(checkpointer=checkpointer)
async def good_workflow(state:WorkState):
    print("======执行正确的工作流 entrypoint=========")
    data = await get_uncertain_data()

    #从task返回结果中取出缓存好的数据
    now_ts = data["ts"]
    r_num = data["rand"]

    print(f"task返回的时间戳：{now_ts}，随机数：{r_num}")
    if r_num>5:
        branch="走A分支，随机数大于5"
    else:
        branch="走B分支，随机数小于5"
    state["current_ts"] = now_ts
    state["rand_num"] = r_num
    state["branch_result"] = branch
    print(f"工作流本次分支决策：{branch}")
    return state

if __name__ == '__main__':
    import asyncio

    print("===测试错误版本=============")
    init_state = WorkState(current_ts=0, rand_num=0, branch_result="")
    bad_builder = StateGraph(WorkState)
    bad_builder.add_node("bad_node",bad_branch_node)

    bad_builder.set_entry_point("bad_node")

    bad_graph = bad_builder.compile(checkpointer=checkpointer)
    config={"configurable":{"thread_id":"test-bad-001"}}

    res1 = bad_graph.invoke(init_state, config=config)
    print(f"第一次执行结果：{res1}")
    print("====模拟中断，再次invoke 相当于重跑========")
    res2 = bad_graph.invoke(res1, config=config)
    print(f"恢复后第二次执行结果：{res2}")

    print("==============测试正确版本：task+entrypoint")
    init_state2=WorkState(current_ts=0, rand_num=0, branch_result="")
    config_good={"configurable":{"thread_id":"test-bad-002"}}
    #第一次运行异步工作流
    res_a = asyncio.run(good_workflow.ainvoke(init_state2, config=config_good))
    print("第一次执行结果：", res_a)
    print("=====模拟中断恢复，再次ainvoke 重跑工作流===========")

    res_b = asyncio.run(good_workflow.ainvoke(res_a, config=config_good))
    print("第一次执行结果：", res_b)