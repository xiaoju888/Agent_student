from typing import Annotated,List
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.graph.message import add_messages
import operator

#1.定义状态 绑定不同的reducer
class ChatState(TypedDict):
    #1.banging内置规约函数 新消息列表追加到原有消息尾部，不会覆盖历史对话
    messages: Annotated[List,add_messages]
    #2.定义标签字符串列表
    tags:Annotated[List[str],operator.add]
    #3.浮点分数
    score:Annotated[float,operator.add]

#1.节点1 ：消息处理节点：
def process_user_messages(state:ChatState)->dict:
    """处理用户消息，生成机器人回复，新增标签"""
    latest_msg = state["messages"][-1]
    #构造机器人回复文本
    reply_content = f"机器人收到消息：{latest_msg.content}"

    #返回状态更新字典：只输出增量数据，合并交给绑定的reducer自动处理
    return {
        "messages":[{"role":"assistant","content":reply_content}],
        "tags":["processed"],
        "score":1.0
    }
#2.节点2：清单分析节点
def add_sentiment_tag(state:ChatState)->dict:
    """"并行执行，情感识别，新增情感标签，"""
    return {
        "tags":["positive"],
        "score":0.5
    }

#构建图：能并行结构
builder = StateGraph(ChatState)

#注册节点：
builder.add_node("process",process_user_messages)
builder.add_node("sentiment",add_sentiment_tag)

#核心逻辑 start起点同时分发流向两个节点，两个节点触发 并行并发执行
builder.add_edge(START,"process")
builder.add_edge(START,"sentiment")

builder.add_edge("process",END)
builder.add_edge("sentiment",END)

graph = builder.compile()

if __name__ == '__main__':
    #构造初始输入状态
    init_input={
        "messages":[{"role":"user","content":"hello，how are you?"}],
        "tags":["greeting"],
        "score":0.0
    }
    result = graph.invoke(init_input)
    print("=======初始输入数据==========")
    print(init_input)
    print("===========运行后最终状态=============")
    print(result)

    """
    原始tags：greeting
    process 新增tags=processed
    sentiment新增tags：positive
    
    reducer函数得到作用：
    1.控制状态更新方式：决定新值如何与现有值合并
        默认行为：新值->直接覆盖旧值
        挂上reducer之后，主动权交给我们：
            使用operator.add：列表追加、数字追加
            使用add_messages：聊天消息持续新增，保存对话上下文
            使用自定义reducer ：字典合并、数组去重、数值截断等自定义规则
    2.处理并行更新：多个节点同时更新同一个字段，保证数据的一致性
       当图里面存在并行分支，多个节点同时修改同一个状态字段
       没有reducer，执行顺序不确定，后面运行完的节点，直接覆盖前面节点的数据，数据丢失，结果错乱
       有reducer：所有节点产生的数据更新收集，按照统一规则合并，不会互相覆盖             
    3.提供灵活性：支持多种合并策略，覆盖、追加、相加
        。.............
    4.增强表达力：支持自定义合并逻辑
        内置reducer能力有限，只能做加减、拼接
        业务需求复杂的时候，内置工具满足不了                               
    """