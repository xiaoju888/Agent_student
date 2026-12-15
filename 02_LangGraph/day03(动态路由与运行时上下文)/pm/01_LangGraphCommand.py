"""
command和条件边的使用区别和场景？
1.条件边：add_conditional_edges
    1.节点函数：只负责执行业务，返回状态更新自带呢，不能决定往哪走
    2.外部路由函数：写在图构建代码中，节点执行完成、状态更新完毕之后，框架调用路由函数，判断下一步跳转到哪个节点
    特点：状态更新逻辑和路右边跳转逻辑 代码位置相互分离
2.command：
    所有逻辑收拢在一起，节点内部执行业务，直接返回command(update=,goto=)
    特点：更新状态、选择下一步节点，全部写在同一个节点函数内部，不需要额外的配置条件边路由

使用场景：
    优先使用command的场景：
        需要更新状态的同时，决定下一步去往哪一个节点
    优先使用条件边的场景：
        只做分支跳转，路由判断过程不需要修改任何状态
区别：
    1.代码位置不同
        条件边：路由函数写在构建图的代码里，和节点相互独立
        command：路由逻辑内嵌在节点函数内部
    2.状态修改时机：
        条件边：节点先更新状态，更新结束之后才执行路由判断
        command：在同一个樊麾指令里，同时定义状态更新——+跳转目标
    3.代码内聚程度：
        条件边：业务逻辑分散
        command：业务逻辑高度内聚，一个节点掌控数据修改与流程走向
    4.图结构复杂度：
        条件边：节点多分支场景，需要写大量的add_conditional_edges
        command：不用频繁定义条件边，图的连线结构更加的简洁

问题：如果节点执行完成，只需要根据现有状态判断结束还是继续循环，不需要新增数据 用哪个？
问题：多智能体轮流工作，切换智能体时必须同步修改当前执行信息，适合哪一个？


父图导航的核心语法：
Command(
update={},
goto="目标父图节点名称",
graph=Command.PARENT-->指定去往最近一层父图
)

状态更新的规则：
子图通过command向父图推送状态更新的时候
如果更细心的字段，附图state和子图state都同时拥有
父图这个字段必须定义reducer合并函数

问题：子图节点返回command，指定goto父图节点，忘记写Command.PARENT 会发生什么？
问题：父子图存在同名共享字段，子图通过父图导航更新该字段，父图状态没有写reducer会怎么样？
"""

from langgraph.graph import StateGraph ,START,END
from typing_extensions import TypedDict
from typing import Annotated
from langgraph.types import Command


#1.定义父图状态结构体
class ParentState(TypedDict):
    messages:Annotated[list,lambda x,y: x+y]
    task_status:str
    subtask_result:str

#2.定义子图状态结构体
class ChildState(TypedDict):
    messages:Annotated[list,lambda x,y: x+y]
    task_status:str
    subtask_result:str
    child_data:str

#3.定义父图节点：主控制体
def main_controller(state:ParentState)->Command[ParentState]:
    print("=========执行节点：main_controller[父图]======")
    #返回command对象 同时修改状态 指定下一跳节点
    return Command(
        update={
            "messages":[("system","启动子任务")]
            ,"task_status":"subtask_started"
        },
        goto="subgraph_node"
    )

#4.父图节点：任务结束：
def task_finisher(state:ParentState)->dict:
    print("=====执行：task_finisher [父图]============")
    return {
        "messages":[("system","任务完成！！！")]
        ,"task_status":"completed"
    }

#5.子图借点：数据处理器
def data_processor(state:ChildState)->Command[ChildState]:
    print("=====执行节点：data_processor 【子图】")
    processed_data="处理后的数据！！！"
    print("处理结果：",processed_data)

    return Command(
        update={
            "messages":[("subtask",f"子任务执行完成：{processed_data}")],
            "subtask_result":processed_data,
            "task_status":"subtask_completed"

        },
        goto="task_finisher"
        ,graph=Command.PARENT
    )


#6.创建并构造子图
def create_subgraph()->StateGraph:
    subgraph_builder = StateGraph(ChildState)
    subgraph_builder.add_node("data_processor",data_processor)
    subgraph_builder.add_edge(START,"data_processor")
    subgraph_builder.add_edge("data_processor",END)
    return subgraph_builder.compile()

#7.构建父图，组装流程、启动运行
def main():
    print("==============Command父图导航演示=============")
    parent_builder = StateGraph(ParentState)

    parent_builder.add_node("main_controller",main_controller)
    parent_builder.add_node("task_finisher",task_finisher)
    parent_builder.add_node("subgraph_node",create_subgraph())

    parent_builder.add_edge(START,"main_controller")
    parent_builder.add_edge("main_controller","subgraph_node")

    graph = parent_builder.compile()

    initial_state={
        "messages":[("user","开始任务")],
        "task_status":"init",
        "subtask_result":""
    }
    print("初始状态：",initial_state)
    result = graph.invoke(initial_state)
    print("最终状态：",result)

if __name__ == '__main__':
    main()