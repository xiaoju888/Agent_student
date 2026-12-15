#1.导入langgraph核心组件
#StateGraph:状态图 langgraph最核心的类，用来构建我们整个工作流图
#MessagesState：是langgraph官网给我们封装好的一套状态模版 专门用于对话场景 它内置了一个message的列表 专门用于存放全部消息对话 我们不用手动定义状态字段
#START:代表流程图的起点，固定常量
#END 代表流程图的终点 执行到END 图就结束了
from langgraph.graph import StateGraph,MessagesState,START,END
from langchain_core.messages import AIMessage,HumanMessage
#{"role":"ai","content":"xxx"}

#定义图节点函数
def mock_llm(state:MessagesState):
    """
    模拟大模型阶段
    参数state：图的全局状态 里面存所有对话消息
    返回值：字典，key对应状态字段messages 值必须是消息对象 不能手写字典
    """
    #错误写法 直接返回字典对象 不要这么写 langgraph不支持
    # return {"messages":[{"role":"ai","content":"hello word！！！"}]}
    #正确的写法：使用AIMessage构造AI消息实例 返回字典
    return {"messages":[AIMessage(content="Hello Word!!!!")]}

#创建状态图，绑定状态模版
graph = StateGraph(MessagesState)

#添加节点：
#add_node 添加节点
graph.add_node(mock_llm)

#添加边 也就是流程连线
graph.add_edge(START,"mock_llm")
graph.add_edge("mock_llm",END)

#编译图
graph = graph.compile()

#调用图invoke执行
response = graph.invoke({"messages": [{"role": "user", "content": "Hi"}]})

print(response)