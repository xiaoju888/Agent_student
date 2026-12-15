import time
from typing_extensions import TypedDict
from langgraph.graph import StateGraph
#内置内存缓存实现，缓存数据存放进内存进程，程序关闭缓存自动销毁
from langgraph.cache.memory import InMemoryCache
#缓存策略配置类，用来配置节点缓存的TTL过期时长等缓存策略
from langgraph.types import CachePolicy


#1.定义工作流状态结构体
class State(TypedDict):
    x:int
    result:int

#实例化流程图构造器 绑定状态约束
builder = StateGraph(State)

#定义业务节点
def expensive_node(state:State)->dict[str,int]:
    """模拟高开销计算任务节点
    state：当前工作流状态快照
    return：状态更新字典，输出运算结果
    """
    time.sleep(2)
    return {"result":state["x"]*2}

#注册节点+绑定缓存策略
builder.add_node("expensive_node",expensive_node,cache_policy=CachePolicy(ttl=3))
#设置流程图入口节点
#set_entry_point 指定整个流程图的起始节点，等价于start指向该节点
builder.set_entry_point("expensive_node")
#设置流程终止节点
#set_finish_point 指定流程图运行结束节点，等价于该节点指向end
builder.set_finish_point("expensive_node")

#编译流程图 全局注意缓存实例
#cache=InMemoryCache() 为整张流程图配置全局内存缓存存储器，节点开启缓存策略后，运算结果会存入该缓存实例
graph = builder.compile(cache=InMemoryCache())

#第一次调用：
#stream_mode="updates" 输出格式为 节点状态更新流，只打印每个节点产生的状态更新内容
print(graph.invoke({"x":5},stream_mode="updates"))
#第二次调用执行
print(graph.invoke({"x":5},stream_mode="updates"))