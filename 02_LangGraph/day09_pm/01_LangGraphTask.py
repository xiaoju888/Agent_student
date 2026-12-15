#1.定义工作流状态
import pprint

from docling.datamodel.service import tasks
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import task
from langgraph.graph import StateGraph
from oauthlib.openid.connect.core import endpoints
from typing_extensions import TypedDict


class WorkState(TypedDict):
    messages:str

#2.实例化检查点存储器
checkpointer = InMemorySaver()

#3.定义节点
def bad_node(state:WorkState):
    print("【bad_node】 正在执行")

    #打开文件 追加一条数据
    with open("bad_result.txt","a",encoding="utf-8") as f:
        f.write(f"bad_node执行 | {state['messages']}\n")
    return state


bad_builder = StateGraph(WorkState)

bad_builder.add_node("bad_write",bad_node)
#设置整个工作流的入口 程序启动第一个运行节点 就启动它
bad_builder.set_entry_point("bad_write")

bad_graph = bad_builder.compile(checkpointer=checkpointer, interrupt_before=["bad_write"])

#1.正确写法：把普通函数标记或者幂等任务
@task
def safe_write_file(content:str):
    print("[safe_write_file] 正在执行")
    with open("safe_result.txt","a",encoding="utf-8") as f:
        f.write(f" task执行：{content}\n")
    return "文件写入完成"
#2.正确节点2：节点内部尽量干净 不直接写IO操作
def good_node(state:WorkState):
    print("【进入good_node】 节点")
    task_result = safe_write_file(state["messages"])
    print(f"task 返回结果：{task_result}")
    return state

#构建正确版本的工作流图的构建器
good_builder = StateGraph(WorkState)
good_builder.add_node("good_write",good_node)
good_builder.set_entry_point("good_write")

good_graph = good_builder.compile(checkpointer=checkpointer, interrupt_before=["good_write"], )

if __name__ == '__main__':
    #初始化状态盒子
    init_state = {"messages": "LangGraph副作用演示内容"}

    thread_id="demo_thread_"
    config={"configurable":{"thread_id":thread_id}}

    # print("===1.启动工作流中断在gbad_graph节点之前")
    # result = bad_graph.invoke(init_state, config=config)
    # print(f"暂停时候的状态：{result}")
    #
    # resume_result = bad_graph.invoke(None, config=config)
    # print(f"第一次恢复完成：{resume_result}")
    print("===1.启动工作流中断在good_write节点之前")
    result = good_graph.invoke(init_state, config=config)
    print(f"暂停后的状态：{result}")
    #第二部第一次恢复执行
    resume_result = good_graph.invoke(None, config=config)
    print(f"第一次恢复完成{resume_result}")

    print("===============模拟故障：时间旅行，回退到节点执行前的快照！！！")
    snapshots = list(good_graph.get_state_history(config))
    revert_snapshot = snapshots[-1]
    print(f"回退到快照：{revert_snapshot.metadata}")
    good_graph.update_state(config,values=revert_snapshot.values)

    resume_result3 = good_graph.invoke(None, config=config)
    print(f" 回退后恢复完成：{resume_result3}")