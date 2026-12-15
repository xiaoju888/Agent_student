from typing import Annotated
from langchain.chat_models import init_chat_model
from typing_extensions import TypedDict
from langchain_core.messages import (BaseMessage,HumanMessage,SystemMessage,RemoveMessage)
from langgraph.graph import StateGraph,START,END,add_messages
from langgraph.checkpoint.memory import InMemorySaver
import os
from dotenv import load_dotenv
load_dotenv()

llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))

#2.自定义状态结构体
class SummaryState(TypedDict):
    #关键点1：messages 必须使用 add_messages 这个 reducer，消息才会在状态里“累加”。
    #之前写成 Annotated[..., "messages"] 里的字符串只是普通元数据，不是 reducer，
    #LangGraph 会退化成 LastValue（覆盖）——每次 invoke 传进来的消息都会把旧消息整个覆盖掉，
    #所以消息数永远到不了阈值，摘要自然永远不会触发。
    messages:Annotated[list[BaseMessage],add_messages]
    summary:str

SUMMARY_TRIGGER = 4   #消息数大于4条时触发摘要
KEEP_LAST = 2         #摘要后保留最近2条消息（最新用户消息 + 上一条AI回复）

#3.定义对话摘要节点，判断消息数量与智慧，超过则合并列式对话生成滚动摘要。精简消息列表
def summarize_node(state:SummaryState):
    print("============正在执行：summarize_node 节点==========")
    messages = state["messages"]
    current_summary = state.get("summary", "")

    print(f"当前的消息总数：{len(messages)}")
    print(f"现有摘要：{current_summary if current_summary else '无'}")
    #设置触发阈值，当消息数量大于4条的时候 启动对话摘要压缩逻辑
    if len(messages) > SUMMARY_TRIGGER:
        print("消息数量超过阈值，开始总结历史对话！！！！")
        #关键点2：只总结“即将被删除”的旧消息。
        #最近 KEEP_LAST 条仍会原样留给 call_model 使用，如果再放进摘要里，
        #保留的消息就会被反复总结，摘要也会越来越臃肿。
        history_messages = messages[:-KEEP_LAST] if KEEP_LAST else messages

        history_prompt=f"""
原有对话摘要：{current_summary}
完整对话记录：
"""
        #循环遍历需要压缩的消息对象，拼接纯文本对话记录送入大模型
        for msg in history_messages:
            #判断消息类型，如果是用户消息，标记为用户
            if isinstance(msg,HumanMessage):
                history_prompt += f"用户：{msg.content}\n"
            else:
                history_prompt += f"AI：{msg.content}\n"
        #在提示词末尾追加指令约束，要求模型结合旧摘要只提炼关键信息，生成简短文本
        history_prompt += "请结合原有摘要，生成一段简短的更新后的对话摘要，保留用户关键信息。"
        #封装提示词 为系统语言，调用大模型执行摘要生成
        new_summary = llm.invoke([SystemMessage(content=history_prompt)]).content

        #关键点3：累加语义下，节点返回消息列表是“追加”而不是“替换”！
        #之前用 operator.add / add_messages + return messages[-2:] 想精简列表，
        #结果一条都没删掉（operator.add 甚至会把最后2条再追加一遍），
        #消息数永远大于阈值，所以每轮都摘要、保留的消息被反复总结。
        #要真正删除消息，必须返回 RemoveMessage 列表。
        delete_messages = [RemoveMessage(id=msg.id) for msg in history_messages]
        print(f"已总结并删除 {len(delete_messages)} 条旧消息，保留最近 {KEEP_LAST} 条")
        return {
            "summary":new_summary,
            "messages":delete_messages,
        }
    else:
        print("消息数量不足，无需总结！！！1")
        return {}

#定义LLM对话节点
def call_model(state:SummaryState):
    print("==========正在执行：call_model 对话生成节点============")
    messages = state["messages"]
    summary = state.get("summary", "")

    context=[]
    if summary:
        context.append(SystemMessage(content=f"【历史对话摘要】{summary}"))
    context.extend(messages)
    print(f"送入大模型消息列表条数：{len(context)}")
    #将组装完成的上下文消息列表传入大模型，调用推理，获取AI返回的消息的对象
    response = llm.invoke(context)
    print(f"AI回复：{response.content}")
    return {"messages":[response]}

#构建工作流
def build_graph():
    checkpointer = InMemorySaver()
    builder = StateGraph(SummaryState)

    builder.add_node("summarize_node",summarize_node)
    builder.add_node("call_model",call_model)

    #添加边
    builder.add_edge(START,"summarize_node")
    builder.add_edge("summarize_node","call_model")
    builder.add_edge("call_model",END)

    graph = builder.compile(checkpointer=checkpointer)

    return graph

def main():
    graph = build_graph()

    config={"configurable":{"thread_id":"1"}}

    print("====第一轮：自我介绍！！！！")
    res1 = graph.invoke(
        #关键点4：summary 只在第一轮初始化一次。之后每轮再传 "summary": ""，
        #会把 checkpointer 里已经生成的摘要覆盖成空串，等于白总结。
        {"messages": [HumanMessage(content="你好，我叫张三，毕业于河南科技大学，计算机专业，爱好跳绳")],
         "summary": ""},
        config=config)

    print(f"当前摘要：{res1.get('summary', '')}")

    print("====第二轮：写一首诗！")
    res2 = graph.invoke(
        {"messages": [HumanMessage(content="写一首关于孤独的诗")]},
        config=config)

    print(f"当前摘要：{res2.get('summary', '')}")
    print("====第三轮：写一首七言诗！")
    res3 = graph.invoke(
        {"messages": [HumanMessage(content="写一首关于爱情的七言诗")]},
        config=config)

    print(f"当前摘要：{res3.get('summary', '')}")
    print("====第四轮：询问我的名字！")
    res4 = graph.invoke(
        {"messages": [HumanMessage(content="我叫什么名字？什么学校？什么专业？")]},
        config=config)

    print(f"当前摘要：{res4.get('summary', '')}")
    print("====第五轮：询问我的名字！")
    res5 = graph.invoke(
        {"messages": [HumanMessage(content="让我们聊聊天气")]},
        config=config)

    print(f"当前摘要：{res5.get('summary', '')}")
    print(f"第五轮结束后的消息条数：{len(res5['messages'])}")


if __name__ == '__main__':
    main()
