from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END

#1.定义流程图状态结构体
class State(TypedDict):
    action:str

#2.定义节点A函数
def node_a(state:State):
    print("===节点A执行完毕----")
    return {}

def node_chat(state):
    #闲聊分支节点，匹配action=chat的时候 执行
    print("===闲聊节点执行====")
    return {}

def node_calc(state):
    print("===计算节点会运行====")
    return {}


#3.定义条件变路由函数 ：
def route_func(state):
    """
    条件路由函数 依赖的分支决策函数
    :param state:
    :return:
    """
    if state["action"]=="chat":
        return "chat_node"
    else:
        return "calc_node"


builder = StateGraph(State)

#向流程图注册节点
builder.add_node("a",node_a)
builder.add_node("chat_node",node_chat)
builder.add_node("calc_node",node_calc)

#搭建流程图有向边
builder.add_edge(START,"a")
#添加条件边 从节点a触发 依赖route_func函数 动态决定下一个节点
# builder.add_conditional_edges(源节点ID，路由函数)
builder.add_conditional_edges("a",route_func)
builder.add_edge("chat_node",END)
builder.add_edge("calc_node",END)

#校验拓扑合法性、、缓存节点配置，生成可以执行的流程图实例
graph = builder.compile()

print(graph.invoke({"action":"calc"}))

"""
注意：路由函数硬性规范
1.入参必须是当前状态state
2.返回值必须是通过add_node注册的节点ID字符串
3.不能直接返回函数，ID字符串大小写要严格匹配
node_chat  而不是 chat_node 节点iD
"""
