"""
langgraph 持久化存储 方式1：内存存储
特点：
    1.数据存在内存，程序关闭后丢失
    2.无需额外安装
    3.适合本地测试

checkpointer检查点核心作用：
开启检查点之后：
    1.每执行完一个节点，自动保存一份状态快照
    2.通过thread_id隔离不同会话
    3.支持中途暂停、异常中断恢复、多轮对话记忆、回溯历史状态

invoke(None, config)：关键规则：
    invoke(状态字典, config) 全新启动/覆盖初始状态运行
    invoke(None, config)：从该thread_id已保存快照继续执行
saved_state.next：
    (nade_name,)：还有节点等待执行，可以断点恢复
    ()：流程正常结束、无后续节点

如果我想修改代码，再流程中间打断，能不能冲中间节点恢复执行呢？

多个invoke使用相同thrad_id 和不同thread_id区别


"""

from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,END,START
from langgraph.checkpoint.memory import InMemorySaver
import operator

#1.定义状态：
class PersistenceDemoState(TypedDict):
    messages:Annotated[list,operator.add]
    step_count=Annotated[int,operator.add]

#2.定义节点函数
def step_one(state: PersistenceDemoState)->dict:
    print("执行步骤：1")
    return {
        "messages":["执行了步骤 1"],
        "step_count":1
    }
def step_two(state: PersistenceDemoState)->dict:
    print("执行步骤：2")
    return {
        "messages":["执行了步骤 2"],
        "step_count":1
    }
def step_three(state: PersistenceDemoState)->dict:
    print("执行步骤：3")
    return {
        "messages":["执行了步骤 3"],
        "step_count":1,
    }
#3.封装构建流程图函数
def create_graph():
    builder = StateGraph(PersistenceDemoState)

    builder.add_node("step_one",step_one)
    builder.add_node("step_two",step_two)
    builder.add_node("step_three",step_three)

    builder.add_edge(START,"step_one")
    builder.add_edge("step_one","step_two")
    builder.add_edge("step_two","step_three")
    builder.add_edge("step_three",END)
    return builder

def main():
    print("==========langgraph 内存持久化演示==============")
    #1.创建内存检查点存储器实例
    memory = InMemorySaver()
    #2.获取流程图构造器
    graph = create_graph()
    #3.遍历流程图 传入 checkpoint=memory 开启状态快照持久化
    app = graph.compile(checkpointer=memory)

    #4.config配置参数 thread_id 会话唯一ID，同一个thread_id共享一套状态快照
    config={"configurable":{"thread_id":"demo_thread_1"}}

    print("1.首次执行工作流：")
    result = app.invoke({"messages": ["开始执行"], "step_count": 0}, config)

    print("执行结果：",result)

    print("2.检查点的存储状态：")
    #get_state 根据会话配置读取存储器中保存的最新状态快照
    saved_state = app.get_state(config)
    print("保存的状态：",saved_state.values)
    print("下一个节点：",saved_state.next)

    print("3.恢复执行工作流：")
    result2 = app.invoke(None, config)
    print("恢复执行结果：",result2)

if __name__ == '__main__':
    main()