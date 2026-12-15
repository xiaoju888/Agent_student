from typing import Optional,Literal,TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph,START,END
from langgraph.types import Command,interrupt
from langchain.tools import tool

class AdvancedFormState(TypedDict):
    name:str | None
    age:int |None
    email:str |None

#收集姓名节点
def get_name_node(state:AdvancedFormState):
    print("==执行节点：get_name_node")
    prompt="请输入你的姓名！！！："
    while True:
        answer = interrupt(prompt)
        print(f"收到用户输入：{answer}")
        if isinstance(answer,str) and len(answer.strip())>0:
            name = answer.strip()
            print(f"姓名验证通过：{name}")
            return {"name":name}

        prompt="姓名不能为空，请重新输入您的姓名！！！！"
#收集年龄节点
def get_age_node(state:AdvancedFormState):
    print("执行节点：get_age_node")
    prompt=f"您好,{state['name']},请输入您的年龄："
    while True:
        answer = interrupt(prompt)
        print(f"收到用户输入：{answer}")
        #情况1 ：用户直接传入整数类型 判断大于0合法年龄
        if isinstance(answer,int) and answer>0:
            print(f"年龄验证通过：{answer}")
            return {"age":answer}
        #情况2：用户传入字符串，尝试转换成整数
        if isinstance(answer,str):
            try:
                age_int = int(answer)
                if age_int > 0:
                    print(f"年龄验证通过：{age_int}")
                    return {"age": age_int}
            except ValueError:
                pass
        prompt=f"{answer} 不是有效的年龄，请输入一个正整数！！！"
def get_eamil_node(state:AdvancedFormState):
    print("执行节点：get_eamil_node")
    prompt=f"你好：{state['name']} 年龄：{state['age']}岁，请输入您的邮箱地址："
    while True:
        answer = interrupt(prompt)
        print(f"收到用户输入：{answer}")
        #邮箱格式校验
        #条件1：输入的必须是字符串
        #条件2：字符串必须包含@符号
        #条件3：字符串必须包含英文.
        if isinstance(answer,str) and "@" in answer and "." in answer:
            email = answer.strip()
            print(f"邮箱格式验证通过：{email}")
            return {"email":email}
        prompt=f"{answer} 不是有效的地址，请输入正确的邮箱格式：zhangsan@qq.com！！！"

def main():
    builder=StateGraph(AdvancedFormState)

    builder.add_node("collect_name",get_name_node)
    builder.add_node("collect_age",get_age_node)
    builder.add_node("collect_email",get_eamil_node)

    #配置边
    builder.add_edge(START,"collect_name")
    builder.add_edge("collect_name","collect_age")
    builder.add_edge("collect_age","collect_email")
    builder.add_edge("collect_email",END)

    checkpointer = MemorySaver()

    graph = builder.compile(checkpointer=checkpointer)


    config={"configurable":{"thread_id":"advanced-form-1"}}

    print("===1.启动高级表单收集工作流=====")
    state_after_name = graph.invoke({"name": None, "age": None, "email": None}, config=config)

    print(f"工作流中断信息：{state_after_name['__interrupt__']}")
    print("输入有效姓名：")
    state_alter_name = graph.invoke(Command(resume="张三"), config=config)
    print(f"工作流中断信息：{state_alter_name['__interrupt__']}")

    print("输入无效年龄：")
    state_alter_age = graph.invoke(Command(resume="二十"), config=config)
    print(f"工作流中断信息：{state_alter_age['__interrupt__']}")

    print("输入有效年龄：")
    state_alter_age = graph.invoke(Command(resume=15), config=config)
    print(f"工作流中断信息：{state_alter_age['__interrupt__']}")

    print("输入有效邮箱。...")
    final_state = graph.invoke(Command(resume="zhangsan@163.com"), config=config)

    print(f"最终状态：{final_state}")
    print(f"姓名：{final_state['name']}")
    print(f"年龄：{final_state['age']}")
    print(f"邮箱：{final_state['email']}")

if __name__ == '__main__':
    main()