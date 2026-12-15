#langgraph事件旅行/状态回溯演示
#生成唯一绘画thread_oid
import uuid
from typing_extensions import TypedDict,NotRequired
from langgraph.graph import StateGraph,START,END
from langgraph.checkpoint.memory import MemorySaver

#1.定义工作流状态：
class TravelState(TypedDict):
    destination:NotRequired[str]
    traffic:NotRequired[str]
    schedule:NotRequired[str]
    checklist:NotRequired[str]

#2.定义节点1：选择目的地：
def choose_destination(state:TravelState):
    print("执行节点：choose_destination")
    dest="杭州西湖"
    print(f"选定目的地：{dest}")
    return {"destination":dest}

#节点2 ：规划交通方式：
def plan_traffic(state:TravelState):
    print("执行节点：plan_traffic")
    dest = state["destination"]
    traffic=f"高铁直达前往{dest}"
    print(f"交通方案：{traffic}")
    return {"traffic":traffic}

#节点3：制定形成方案
def make_schedule(state:TravelState):
    print("执行节点：make_schedule")
    #读取状态中保存的目的地
    dest = state["destination"]
    traffic = state["traffic"]
    #结合目的地、交通方式、拼接完整的形成描述 模式LLM输出
    schedule=f"{traffic}:白天游览：{dest}，傍晚湖边散步！！！"
    print(f"形成方案：{schedule}")
    return {"schedule":schedule}
#4.节点4：生成出行清单
def build_checklist(state:TravelState):
    print("执行节点：build_checklist")
    schedule = state["schedule"]
    #根据行程内容，生成配套可携带物品清单 ，模拟AI推理
    checklist=f"依据形成：{schedule}  携带：雨伞、充电宝、相机！！！"
    print(f"出行清单：{checklist}")
    return {"checklist":checklist}

def main():
    print("====langgraph时间旅行演示：旅行规划==========")
    workflow = StateGraph(TravelState)

    #向图中注册节点
    workflow.add_node("choose_destination",choose_destination)
    workflow.add_node("plan_traffic",plan_traffic)
    workflow.add_node("make_schedule",make_schedule)
    workflow.add_node("build_checklist",build_checklist)

    #配置节点之间串行流程连线 定义执行顺序
    workflow.add_edge(START,"choose_destination")
    workflow.add_edge("choose_destination","plan_traffic")
    workflow.add_edge("plan_traffic","make_schedule")
    workflow.add_edge("make_schedule","build_checklist")
    workflow.add_edge("build_checklist",END)

    checkpointer = MemorySaver()

    graph = workflow.compile(checkpointer=checkpointer)

    thread_cfg={
        "configurable":{
            "thread_id":str(uuid.uuid4()),
        }
    }
    print("==步骤1 ：运行完整旅行固化 原始目的地 杭州西湖")
    pan_v1 = graph.invoke({}, thread_cfg)
    print(f"目的地：{pan_v1['destination']}")
    print(f"交通：{pan_v1['traffic']}")
    print(f"行程：{pan_v1['schedule']}")
    print(f"清单：{pan_v1['checklist']}")

    print("步骤2：======查询本次会话所有历史状态快照===============")
    history = list(graph.get_state_history(thread_cfg))
    for index,data in enumerate(history):
        print(f"{index},下一步将要运行的节点：{data.next}")
        print(f"  快照状态数据：{data.values}")

    print("步骤3：选中目的地后的快照：准备修改目的地")
    target_snapshot = history[2]
    print(f"选中快照，下一步待执行节点：{target_snapshot}")
    print(f"快照原有状态：{target_snapshot.values}")

    new_thread_cfg = graph.update_state(target_snapshot.config, values={"destination": "厦门鼓浪屿"})
    print(f"修改完成，生成新检查点配置：{new_thread_cfg}")


    print("步骤4：从修改点重新运行，生成第二套炉型方案：")
    plan_v2 = graph.invoke(None, new_thread_cfg)
    print(f"新目的地：{plan_v2['destination']}")
    print(f"交通：{plan_v2['traffic']}")
    print(f"行程：{plan_v2['schedule']}")
    print(f"清单：{plan_v2['checklist']}")


    print("步骤5：前后两套方案对比=========")
    print("1.前往杭州西湖：")
    print(f" {pan_v1['destination']} | {pan_v1['traffic']} | {pan_v1['schedule']}")
    print("2.前往厦门彭浪屿：")
    print(f"{plan_v2['destination']} | {plan_v2['traffic']} | {plan_v2['schedule']}")
if __name__ == '__main__':
    main()