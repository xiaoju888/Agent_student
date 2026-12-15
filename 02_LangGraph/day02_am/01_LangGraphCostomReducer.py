#自定义reduce函数 自己控制状态如何合并
"""
reducer函数固定格式：
def custom_reducer(old_value, new_value):
    #自己写合并逻辑
    return 合并之后的结果

metadata: Antotated[Dict[str,Any],custom_reducer]
"""

from typing import Any,Annotated,Dict
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END

#1.自定义reduce函数
def dict_merge_reducer(old_value:Dict[str,Any],new_value:Dict[str,Any])->Dict[str,Any]:
    """逻辑：保留旧字段，把新字段合并进去，如果key重名 新值覆盖旧值"""
    merged = old_value.copy()
    merged.update(new_value)
    return merged

#2.定义图全局状态结构体
class GraphState(TypedDict):

    metadata: Annotated[Dict[str,Any],dict_merge_reducer]

#3.定义业务节点
def node_1(state:GraphState):
    return {"metadata":{"timestamp":"2026-11-11","version":1.0}}

#4.构建流程图
builder = StateGraph(GraphState)
#注册节点
builder.add_node("node1",node_1)

#5.有向边
builder.add_edge(START,"node1")
builder.add_edge("node1",END)

#编译图，校验拓扑、缓存各个字段绑定的reduce函数 构建执行调度器
grap = builder.compile()
#定义初始状态
init_state={"metadata":{"user_name":"zhangsan","session":"abc","version":2.0}}
result = grap.invoke(init_state)
print(result)

print("==========自定义reducer 实现数值乘法===========")
#1.全局全局布尔标记变量
_is_initital_call=True

#2.自定义乘法规约函数
def my_mul_reducer(current_value:float,new_value:float)->float:
    global _is_initial_call
    #打印运行日志：
    print(f"reducer被调用：currnet_value={current_value}，new_value={new_value}，is_initial_call={_is_initial_call}")
    #分支判断，判定本次reduce是否为langgraph框架初始化阶段触发
    if _is_initial_call:
        #初始化阶段，不执行乘法运算，直接接纳外部传入的初始值
        _is_initial_call=False
        return new_value
    else:
        return current_value*new_value
    # if current_value!=0.0:
    #     return current_value*new_value
    # else:
    #     return new_value

#3.定义整张图统一共享的状态结构体
class MultiplyState(TypedDict):
    factor:Annotated[float,my_mul_reducer]

#定义节点：
def mul_by_tow(state:MultiplyState)->dict:
    return {"factor":2.0}

#定义节点：
def mul_by_zero(state:MultiplyState)->dict:
    return {"factor":0.0}

#定义入口函数
def run_demo():

    global _is_initial_call
    print("================1.正常单次乘法操作==================")
    _is_initial_call=True
    builder = StateGraph(MultiplyState)
    builder.add_node("mul_by_tow",mul_by_tow)
    builder.add_edge(START,"mul_by_tow")
    builder.add_edge("mul_by_tow",END)

    graph = builder.compile()
    result = graph.invoke({"factor": 5.0})
    print(f"初始状态：{{'factor':5.0}}")
    print(f"执行结果：{result}")

def run_demo2():
    print("===================演示 乘以-边界操作==================")
    _is_initial_call=True
    builder = StateGraph(MultiplyState)
    builder.add_node("mul_by_zero",mul_by_zero)

    builder.add_edge(START,"mul_by_zero")
    builder.add_edge("mul_by_zero",END)
    graph = builder.compile()
    result = graph.invoke({"factor": 6.0})
    print(f"初始状态：{{'factor':6.0}}")
    print(f"执行结果：{result}")

def run_demo3():
    print("-==-=================连续 串行多节点乘法操作==================")
    global _is_initial_call
    _is_initial_call=True
    builder = StateGraph(MultiplyState)

    #注册三个节点：
    builder.add_node("mul_by_tow_1",mul_by_tow)
    builder.add_node("mul_by_zero",mul_by_zero)
    builder.add_node("mul_by_tow_2",mul_by_tow)
    #搭建串行流转链路
    builder.add_edge(START,"mul_by_tow_1")
    builder.add_edge("mul_by_tow_1","mul_by_zero")
    builder.add_edge("mul_by_zero","mul_by_tow_2")
    builder.add_edge("mul_by_tow_2",END)

    graph = builder.compile()
    result = graph.invoke({"factor": 3.0})
    print(f"初始状态：{{'factor':3.0}}")
    print(f"执行结果：{result}")

if __name__ == '__main__':
    run_demo()
    run_demo2()
    run_demo3()