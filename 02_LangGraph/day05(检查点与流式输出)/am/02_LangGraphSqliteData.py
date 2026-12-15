import operator
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import StateGraph,START,END
import sqlite3

"""
sqlitesave和inmemorysaver的区别：
    inmemorysaver：快照保存在内存，程序关闭数据消失
    sqlitesaver：快照持久写入磁盘.db文件 重启冲虚依然可以读取thread_id对应的状态
"""
#1.定义状态：
class MyState(TypedDict):
    messages:Annotated[list,operator.add]

#定义节点函数— node_1
def node_1(state: MyState):
    return {"messages":["abc","def"]}

#主函数
def main():
    #1.创建sqlite数据库开连接
    #database:数据库存放文件的位置
    #check_same_thread=False 关闭线程检测，允许多线程共用连接，
    conn = sqlite3.connect(database="./sqlite_data/langgraph_sqlite", check_same_thread=False)
    #2.使用数据库连接构造sqlite持久化器
    memory = SqliteSaver(conn=conn)

    #实例化流程图构造器
    builder = StateGraph(MyState)
    builder.add_node("node_1",node_1)
    builder.add_edge(START,"node_1")
    builder.add_edge("node_1",END)

    graph = builder.compile(checkpointer=memory)

    config={"configurable":{"thread_id":"2"}}

    #根据会话地址 从sqlite中读取当前最新的状态快照
    initial_state = graph.get_state(config)
    print("初始状态：",initial_state)

    #执行工作流：
    result = graph.invoke({"messages": []}, config)
    print("执行结果：",result)

    #工作流执行完毕 再次读取持久化保存的最终状态快照：
    final_state = graph.get_state(config)
    print("最终状态：",final_state)
    conn.close()

if __name__ == "__main__":
    main()