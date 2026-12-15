from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.types import Command
from langgraph.runtime import Runtime
from langchain_core.messages import AIMessage,HumanMessage
from dataclasses import dataclass

"""
state和context的区别：
state：
    用途：业务数据：对话、查询结果、流程中间数据
    可修改：节点内可以更新变更
    生命周期：流程全成流转，会持久化、存入快照
    传递方式：invoke第一个参数
    作用范围：业务数据，对外交互
context：
    用途：运行时依赖配置
    可修改：只读，节点内部不能修改context
    生命周期：单次invoke有效，不会保存到工作流快照
    传递方式：invoke 第二个独立参数
    作用范围：基础设施配置，不参与业务流转
"""
#1.定义流程图业务状态
class AgentState(TypedDict):
    messages:Annotated[list,lambda x,y:x+y]
    response:str

#2.定义上下文结构体
@dataclass
class ContextSchema:
    model_name:str
    db_connection:str
    dashscope_api_key:str


#处理用户消息
def process_message(state:AgentState,runtime:Runtime[ContextSchema])->dict:
    print("=========执行节点：process_message")
    
    #使用三元表达式做边界判断，如果消息列表不为空，读取最后一条消息内容，如果为空，赋值空字符串，防止代码报错
    last_message = state["messages"][-1].content if state["messages"] else ""
    print(f"用户消息：{last_message}")
    #通过runtime运行时的容器，地球预先传入的上下文对象，获取模型名称
    model_name = runtime.context.model_name
    db_connection = runtime.context.db_connection
    dashscope_api_key = runtime.context.dashscope_api_key
    
    print(f"使用deepseek模型：{model_name}")
    print(f"mysql数据库连接：{db_connection}")
    print(f"deepseek密钥前缀：{dashscope_api_key[:5]}****")
    
    response=f"使用deepseek {model_name} 处理了您的请求，已经连接到mysql数据库：{db_connection}"
    return {
        "messages":[AIMessage(content=response)],
        "response":response
    }

#节点函数：生成最终的响应
def generate_response(state:AgentState,runtime:Runtime[ContextSchema])->dict:
    print("=====执行节点：generate_response====")
    model_name = runtime.context.model_name
    print(f"调用deepseek模型：{model_name} 生成最终的响应！！！")
    previous_response = state["response"]
    finnal_response = f"{previous_response} \n\n这是通过deepseek大模型服务：{model_name} 生成的完整响应！！1"
    
    return {
        "messages":[AIMessage(content=finnal_response)],
        "response":finnal_response
    }

#定义主函数：
def main():
    print("=========context schema 演示 ==========")

    builder = StateGraph(AgentState, context_schema=ContextSchema)

    #向流程图注册节点
    builder.add_node("process_message",process_message)
    builder.add_node("generate_response",generate_response)

    #配置静态有向流转边
    builder.add_edge(START,"process_message")
    builder.add_edge("process_message","generate_response")
    builder.add_edge("generate_response",END)

    graph = builder.compile()

    initial_state={
        "messages":[HumanMessage(content="帮我查询最新的订单信息！！！")],
        "response":""
    }

    #实例化定义的contextschema上下文对象 统一存放 外部依赖的配置
    context = ContextSchema(model_name="deepseek-flash",
                           db_connection="mysql+pymysql://root:123456@localhost:3306/deepseek_flash",
                           dashscope_api_key="sk-wsh-123456789")
    print(f"初始状态：{initial_state}")
    print("上下文信息：",{
        "model_name":context.model_name,
        "db_connection":context.db_connection,
        "dashscope_api_key":context.dashscope_api_key
    })

    print("="*150)

    result = graph.invoke(initial_state, context=context)
    print("最终状态：",result)
    print("="*150)
    print("最终响应：")
    print(result["response"])

if __name__ == '__main__':
    main()