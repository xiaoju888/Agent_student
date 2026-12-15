from _pytest._io import pprint
from langgraph.func import entrypoint
from langgraph.checkpoint.memory import InMemorySaver

checkpoint = InMemorySaver()

@entrypoint(checkpointer=checkpoint)
def chat_robot(user_msg,*,previous):
    #读取上一轮保存在检查点的历史对话
    history = previous if previous else []
    print(f"【本轮读取到的历史记录】：{history}")

    #拼接上一轮对话 追加用户当前消息
    new_history = history + [("用户", user_msg)]

    reply=f"收到你的消息：{user_msg}"

    #使用entrypoint.final 保存数据
    return  entrypoint.final(value=reply,save=new_history)

if __name__ == '__main__':

    config={
        "configurable":{"thread_id":"shop_001"}
    }

    print("====第一轮调用------")
    res1 = chat_robot.invoke("你好", config=config)
    print("【外部拿到的返回结果】：",res1)

    print("========第二轮调用=============")
    res2 = chat_robot.invoke("今天天气怎么样？", config=config)
    print("【外部拿到的返回结果】：",res2)