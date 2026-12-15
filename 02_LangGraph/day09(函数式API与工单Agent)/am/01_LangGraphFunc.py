from langgraph.func import entrypoint
from langgraph.checkpoint.memory import InMemorySaver

#1.创建内存检查点对象
checkpointer = InMemorySaver()

#2.使用entrypoint装饰器标记函数为工作流入口函数
@entrypoint(checkpointer=checkpointer)
def chat_bot(user_input:dict,*,previous,config):
    """
    user_input：业务传入参数（唯一位置参数）
    previous：框架自动注入 直接等于上一轮函数返回值dict
    config：框架自动注入，获取运行配置、thread_id
    """
    #从config中取出当前会话唯一标识thread_id
    thread_id = config["configurable"]["thread_id"]
    print("【会话ID】：", thread_id)

    #判断是否存在上一轮执行数据
    if previous is not None:
        #previous.state
        last_reply = previous.get("reply", "无历史恢复")
        print("【断点历史回复】：", last_reply)
    else:
        last_reply = "暂无历史对话"
    #从本次传入的输入参数读取用户名
    name = user_input["name"]
    #从本次传入的参数读取用户问题
    question = user_input["question"]

    #拼接恢复文本 把当前提问和历史回复 组合在一起 验证记忆的能力
    reply=f"你好：{name}，你提问：{question}，上一轮对话记录：{last_reply}"

    return {
        "reply":reply,
        "question":question,
    }

if __name__ == '__main__':
    #1.定义会话配置
    run_config={
        "configurable": {"thread_id":"chat_001"}
    }
    print("=== 第一轮执行===========")
    res1 = chat_bot.invoke(input={"name": "小明", "question": "什么是Functional API？"}, config=run_config)

    print("第一轮结果：", res1)

    print("========第二轮执行------- 读取上一轮的状态")
    res2 = chat_bot.invoke(input={"name": "小明", "question": "@entrypoint作用是什么？"}, config=run_config)
    print("第二轮结果：", res2)

"""
functionalAPI 与StateGraph核心区别：
    stateGraph传统图API：
        1.预先定义全局state字典，所有节点读写同一份状态
        2.检查点保存的是全局状态对象
    functionalAPI：entrypoint：
        1.没有全局共享状态
        2.previous=上一次entrypoint函数return的返回值
        3.检查点只保存函数上一轮返回结果
        4.函数内部所有变量都是局部变量，不会自动持久化，只有return出去的数据才会被保存
"""