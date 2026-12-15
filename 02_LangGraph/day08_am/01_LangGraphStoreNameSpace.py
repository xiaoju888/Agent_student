"""
需求：电商智能体的案例：
    1.用户发起新对话 thread_999
    2.节点第一步，调用store长期记忆，读取该用户会员等级、默认收件地址
    3.进入业务流程，所有的临时回答、本次订单信息全部保存在短期记忆中
    4.用户对话里修改收件地址，代码主动调用store.put 更新长期记忆
    5.用户退出聊天
    6.几天后用户新建会话 thread_1000
        短期记忆清空，但长期记忆里的新的收件地址还依然存在，可以重载

"""
import json

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START,END
from typing import  Annotated
from typing_extensions import TypedDict
from langchain.chat_models import init_chat_model
import operator
from langchain_core.messages import HumanMessage
from langgraph.store.memory import InMemoryStore
import os
from dotenv import load_dotenv
load_dotenv()
#1.配置大模型：
llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#2，定义会话状态
class ChatState(TypedDict):
    messages:Annotated[list,operator.add]

#3.定义聊天节点
def chatbot_node(state: ChatState,*,store):
    print("执行：chatbot_node")
    user_id="user_001"
    #从账期记忆读取用户信息
    namespace=("user_profile",)
    #在命名空间内，根据user_id读取记忆条目
    profile_item = store.get(namespace, user_id)
    #如果查询到记录 就取出value，没有记录则为空字典
    user_profile = profile_item.value if profile_item else {}
    print(f"读取长期记忆用户档案：{user_profile}")

    #组装提示词，带上用户历史档案：
    prompt_prefix=f"""
    你是友好AI助手。
    下面是该用户长期档案信息：{user_profile}
    你要记住用户信息，正常对话。
    当用户主动介绍自己信息时，提取【姓名、城市、爱好】是那个信息更新档案
    只输出自然对话，不要额外解释
"""
    #系统提示词放在最前面，拼接当前对话 所有对话消息送入大模型
    input_messages = [HumanMessage(content=prompt_prefix)] + state["messages"]
    response = llm.invoke(input_messages)

    #调用模型，判断是否需要更新长期记忆
    extract_prompt=f"""
请分析用户最新的额对话内容，对比已有方案 {user_profile}
如果用户提供了新信息，输出JSON格式，只包含：name/city/hobby；没有新信息返回空字典{{}}。
用户消息：{state["messages"][-1].content}
输出示例：{{"name":"张三","city":"郑州","hobby":"健身"}}
禁止输出多余文字
"""
    # 单独一轮LLM调用，专门做信息抽取
    extract_res = llm.invoke([HumanMessage(content=extract_prompt)])
    #清洗模型樊麾的文本，转换成字典
    try:
        new_info = json.loads(extract_res.content.strip())
        #判断：是字典并且存在有效消息
        if isinstance(new_info, dict) and new_info:
            user_profile.update(new_info)
            store.put(namespace, user_id, user_profile)
            print("更新长期记忆档案：",user_profile)
    except Exception as e:
        print("暂无新信息需要保存：",e)

    return {"messages":[response]}


#构建graph
def build_graph():
    #实例化长期记忆
    store = InMemoryStore()
    checkpointer = InMemorySaver()

    builder = StateGraph(ChatState)

    builder.add_node("chatbot",chatbot_node)

    builder.add_edge(START,"chatbot")
    builder.add_edge("chatbot",END)

    #编译图：同时挂在 短期检查点 和长期检查点
    graph = builder.compile(checkpointer=checkpointer, store=store)

    return graph

def main():
    graph = build_graph()

    print("==========1.会话1：thread_id=session_a")
    session_a = {"configurable":{"thread_id":"session_a"}}
    #用户第一次自我介绍
    res1 = graph.invoke({"messages": [HumanMessage(content="你好，我叫张三，居住在郑州，喜欢骑行")]}, config=session_a)
    res2 = graph.invoke({"messages": [HumanMessage(content="很高兴和你聊天")]}, config=session_a)
    print(f"AI回答：{res1['messages'][-1].content}")
    print(f"AI回答：{res2['messages'][-1].content}")


    print("==========2.会话2：新建会话B thread_id=session_b 全新会话")
    session_b = {"configurable": {"thread_id": "session_b"}}
    res3 = graph.invoke({"messages": [HumanMessage(content="你还记得我是谁，平时喜欢做什么吗？")]}, config=session_b)
    print(f"AI回答：{res3['messages'][-1].content}")

if __name__ == '__main__':
    main()