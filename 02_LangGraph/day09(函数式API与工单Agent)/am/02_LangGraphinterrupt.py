from langgraph.func import entrypoint
from langgraph.types import interrupt,Command
from langgraph.checkpoint.memory import InMemorySaver

#1.创建内存检查点
checkpointer = InMemorySaver()


#2,使用entrypoint装饰定义函数时工作流入口
@entrypoint(checkpointer=checkpointer)
def buy_fruit(input_info:dict):
    print("1.步骤1：进入采购流程")
    fruit = input_info["fruit"]
    num = input_info["num"]

    #触发工作流中断 向外抛出暂停信号
    user_confirm = interrupt(f"请问确认购买：{num}斤{fruit}吗？请输入【确认】继续")

    #等待外部使用command恢复执行后，代码从次数继续往下跑
    if user_confirm=="确认":
        return {"result":f"下单成功，购买{num}斤{fruit}"}
    else:
        return {"result":"已取消采购！！！"}

if __name__ == '__main__':
    config={
        "configurable":{"thread_id":"shop_001"}
    }

    print("===第一次调用，运行到interrupt自动暂停========")
    res1 = buy_fruit.invoke(input={"fruit": "苹果", "num": 5}, config=config)

    print("第一次运行返回：",res1)

    print("=====使用command恢复工作流===========")
    res2 = buy_fruit.invoke(input=Command(resume="确认"), config=config)

    print("恢复执行最终结果：",res2)