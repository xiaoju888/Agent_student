"""
map和reduce的机制：
1.上游节点生成动态长度的列表 运行时才知道有多少条数据
2.把列表里面每一条数据，单独交给同一个节点去并行/依次处理
3.所有节点执行完成后，把所有结果汇总合并

核心内容：
1.动态路通
2.独立状态隔离
3.自动结果hinge
4.使用位置 只能在条件边的路由函数中返回

send对象的作用：
1.执行要启动的节点名称
2.传入局部状态参数
"""

from langgraph.graph import StateGraph,START,END
from typing import Annotated ,List,Sequence
from typing_extensions import TypedDict
from langgraph.types import Send

class OverallState(TypedDict):
    subjects:List[str]
    jokes:Annotated[List[str],lambda x,y:x+y]

#定义map阶段上游节点，生成待处理数据列表
def generate_subjects(state:OverallState)->dict:
    """生成需要处理的主题列表"""
    print("执行节点：generate_subjects")
    subjects=["猫","狗","程序员"]
    print(f"生成的主题列表：{subjects}")
    return {"subjects":subjects}

#MAP任务节点，单个主题生成笑话
def make_joke(state:OverallState)->dict:
    """为单个主题生成笑话"""
    subject = state.get("subject", "未知")
    print(f"执行节点：make_job，处理主题：{subject}")

    #构造主题与笑话映射字典
    jokes_map={
        "猫":"猫把程序员刚写了一半的代码稿踩出一串乱码，程序员非但没生气，还摸着猫脑袋夸：“你这随机生成的测试用例，比我想的全多了",
        "狗":"狗蹲在工位旁边陪程序员改了三小时bug，最后叼来一根磨牙棒，程序员愣了半天：“你是让我啃完这个，接着回来跟bug死磕是吧？",
        "程序员":"程序员半夜调试程序的时候，屏幕里突然飘出来一个未知弹窗：“别改了，我是你写的第一个bug，我在你电脑里住五年了，求你别删我。",
        "未知":"未知生物半夜溜进程序员家里，翻了一圈留下一张纸条：“看了你的代码，我决定回母星重新学一遍编程基础"
    }
    #根据主题取出对话笑话
    joke = jokes_map.get(subject, f"这是一个关于：{subject} 的即兴笑话")
    print(f"生成笑话：{joke}")
    return {"jokes":[joke]}

#条件路由函数 生成send任务列表
def map_subjects_to_jokes(state:OverallState)->Sequence[Send]:
    print("执行条件边函数：map_subjects_to_jokes")
    subjects = state["subjects"]
    print(f"映射主题到joke任务：{subjects}")

    #列表推导式，遍历每一个主题，创建Send对象
    #send(目标节点,局部状态字典)
    send_list = [Send("make_joke", {"subject": subject}) for subject in subjects]
    print(f"生成Send对象列表：{send_list}")

    return send_list

def main():
    print("=========MAP-REDUCE 模式演示=========")
    builder = StateGraph(OverallState)

    builder.add_node("generate_subjects",generate_subjects)
    builder.add_node("make_joke",make_joke)
    #添加普通边
    builder.add_edge(START,"generate_subjects")
    #添加条件边 返回send列表实现任务分支
    builder.add_conditional_edges(
        "generate_subjects",
        map_subjects_to_jokes
    )
    #添加普通边
    builder.add_edge("make_joke",END)
    graph = builder.compile()

    #定义全局状态：
    initial_state = {"subjects": [], "jokes": []}
    print(f"初始状态：{initial_state}")

    #invoke同步执行工作流
    result = graph.invoke(initial_state)
    print("最终结果：",result)

if __name__ == '__main__':
    main()