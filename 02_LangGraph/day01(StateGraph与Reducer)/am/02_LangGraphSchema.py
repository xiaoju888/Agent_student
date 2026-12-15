from langgraph.graph import StateGraph ,START,END
from typing_extensions import TypedDict

#1.定义inputState类
class InputState(TypedDict):
    question:str

#2.定义outputstate类
class OutputState(TypedDict):
    answer:str


#3.定义全局共享类
class OverallState(InputState, OutputState):
    pass

#4.定义节点函数
def answer_node(state:InputState):
    """
    处理输入并生成答案的节点：
    Args:
        state：输入状态：
    returns:
        dict：包含答案的字典
    """
    print(f"======执行：answer_node 节点：")
    print(f"输入：:{state}")
    answer="再见" if "bye" in state["question"].lower() else "你好"
    result={"answer":answer,"question":state["question"]}

    #打印本节点返回出去的字典
    print(f"输出：:{result}")
    return result

#定会一个全局公共状态类
class OverallStatePrivate(TypedDict):
    a:str
"""
私有状态的规则：
1.私有字段不会写入全局状态存储
2.仅仅传递给直接连接的下一个节点
3.再往后的节点 完全看不到这个私有字段
"""


#定义node1output 私有状态
#没有定义在全局状态里的key =Sioux状态
#私有状态的规则：你不会写入全局状态，只传递给直接连接的下一个节点，跨节点直接消失
class Node1Output(TypedDict):
    private_data:str

#1.定义node1 读取全局状态
def node_1(state:OverallStatePrivate)->Node1Output:
    """
    第一个节点生成私有数据
    Args:
        state：整体状态
    returns:
        dict：抱哈私有数据的字典
    """
    output={"private_data":"由node_1设置"}
    print(f"进入node_1节点：")
    print(f"输入：:{state}")
    print(f"返回：:{output}")
    return output

#定义node2input
class Node2Input(TypedDict):
    private_data:str

#定义node2节点
def node_2(state:Node2Input)->OverallStatePrivate:
    """
    第二个节点：可以访问node1的私有数据
    args
        state：包含私有数据的输入状态
    returns
        dict：更新的整体状态
    """
    output={"a":"由node_2设置"}
    print(f"进入node_2节点：")
    print(f"输入：:{state}")
    print(f"输出：:{output}")
    return output

#定义node2：
def node_3(state:OverallStatePrivate)->OverallStatePrivate:
    """
    第三个节点：只能访问整体状态：
    args：
        state：整体状态
    returns
        dict：更新后的整体状态
    :param state:
    :return:
    """
    output={"a":"由 node_3 设置"}
    print("进入 node_3 节点：")
    print(f"输入：:{state}")
    print(f"输出：:{output}")
    return output


#定义方法 演示输入输出模式
def demo_input_output_schema():
    print("=========演示输入输出模式========")
    builder = StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)

    #使用add_node
    builder.add_node("answer_node",answer_node)
    #源节点
    builder.add_edge(START,"answer_node")
    builder.add_edge("answer_node",END)
    #调用
    graph = builder.compile()
    #graph.invoke 执行
    result = graph.invoke({"question": "你好"})

    print(f"图调用结果：:{result}")

    print()

#演示私有状态传递
def demo_private_state():
    print("===========演示私有状态传递================")
    builder = StateGraph(OverallStatePrivate).add_sequence([node_1, node_2, node_3])

    #设置流程的取点
    builder.add_edge(START,"node_1")
    graph = builder.compile()

    #invoke传入初始全局状态
    response = graph.invoke({"a": "在开始时设置"})
    print(f"图调用的时候输出：:{response}")

def main():
    demo_input_output_schema()
    demo_private_state()
    print("=========演示完成-=-========")

if __name__ == '__main__':
    main()