from typing import TypedDict,Annotated
from langgraph.types import interrupt, Command
from langgraph.graph import StateGraph
from langgraph.constants import START
from langgraph.checkpoint.memory import MemorySaver
import operator
#1.定义工作流状态
class MyState(TypedDict):
    state_1:str
    state_2:Annotated[list,operator.add]

#定义节点：
def node_1(state:MyState):
    print("进入：node_1")

    res = interrupt({"key_1": "value1", "key_2": "value2"})

    #工作流被外部唤醒，恢复执行之后 运行到这
    #将人工交互返回的结果res 更是心道状态中
    return {"state_2":res}



graph = StateGraph(MyState)
graph.add_node(node_1)
graph.add_edge(START,"node_1")

checkpointer = MemorySaver()
graph = graph.compile(checkpointer=checkpointer)
config={"configurable":{"thread_id":1}}

invoke_result = graph.invoke({"state_1": "test", "state_2": ["1"]}, config=config, )

print(invoke_result["__interrupt__"])

print("=======恢复中断 --核心新增代码")
resume_result = graph.invoke(
    Command(resume=["the value returned to interrupt invoke"]),
    config=config)

print("=====打印恢复完成后的最终状态===========")
print(resume_result)








