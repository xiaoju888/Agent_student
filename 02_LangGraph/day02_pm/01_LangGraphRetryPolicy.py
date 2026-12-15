"""
RetryPolicy昂用的可配置参数：、
1.max_attempts：最大重试次数
2.initial_delay：第一次重跑前等待多久 单位是秒
3.backoff_factor：退避洗漱，实现指数退避 防止短时间大量请求 压垮服务器
4.retry_on：可以传入自定义函数，我们自己决定哪些异常需要重试，哪些直接放弃

注意：
1.不要对所有异常无脑重试
2.谨慎给带有写入、发送消息的节点开启重试
3.最适合开启重试的场景：调用lLM、第三方接口、数据库顺接连接失败

问题：代码中 写了 int("abc")-->valueerror，节点开启重试策略，他会自动重试吗？
    不会，
问题：调用deepseek接口，网络超时导致连接失败，会触发重试吗？
    会
"""

from typing import Dict,Any
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.types import RetryPolicy

#1.定义流程图全局状态的结构体
class State(TypedDict):
    result:str

#2.定义一个全局辅助计数器
attempt_counter=0

#3.定义核心业务点：模拟不稳定api调用
def unstable_api_call(state:State) -> Dict[str, Any]:
    """设计逻辑，前2次调用主动抛出异常 模拟失败 第三次调用正常返回成功"""
    global attempt_counter
    attempt_counter+=1
    print(f"尝试调用API，这是第：:{attempt_counter} 次尝试")

    if attempt_counter<3:
        raise Exception(f"模拟API调用失败：尝试：:{attempt_counter}")
    else:
        return {"result":f"API 调用成功，经过：{attempt_counter} 次尝试！！！"}

#4.定义自定义重试判定回调函数
def custom_retry_on(exception:Exception) -> bool:
    """自定义异常重试判定规则：
    作用替换框架内置异常黑名单，由自己决策哪些异常可以重试 如果返回true 允许执行重试，如果返回false 终止重试 异常直接向上传递"""
    if "模拟API调用失败" in str(exception):
        print(f"捕获到可重试异常：{exception}")
        return True
    print(f"捕获到不可重试的异常：{exception}")
    return False

#5.定义对照测试节点 抛出黑名单异常
def value_error_call(state:State) -> Dict[str, Any]:
    print("调用会抛出 valueerror的节点！！！")
    raise ValueError("模拟ValueError 异常！！！")

#6.定义主函数
def run_demo():
    #1.声明使用全局计时器变量
    global attempt_counter
    #实验开始前 重置计数器
    attempt_counter=0

    print("==============langGraph节点重试策略演示===============================")
    #1.实例化流程图构造器 绑定状态结构体 约束整整图的状态格式
    builder1 = StateGraph(State)
    #2.向流程图注册业务节点
    #注意：max_attempts是总执行次数=1次首次执行+最多2次执行，不是额外重试3次
    builder1.add_node("unstable_call",unstable_api_call,retry_policy=RetryPolicy(max_attempts=3))
    #3.添加有向变
    builder1.add_edge(START,"unstable_call")
    builder1.add_edge("unstable_call",END)
    graph1 = builder1.compile()

    print("===========测试默认重试策略-=--============")
    result = graph1.invoke({"result": ""})
    print(f"最终结果：:{result}")

    print("===================案例2：自定义重试策略演示-------------------")
    attempt_counter=0
    #实例化第二章流程图构造器
    builder2=StateGraph(State)
    builder2.add_node(
        "custom_retry_call",
        unstable_api_call,
        retry_policy=RetryPolicy(max_attempts=3,retry_on=custom_retry_on),
    )
    builder2.add_edge(START,"custom_retry_call")
    builder2.add_edge("custom_retry_call",END)

    graph2 = builder2.compile()
    print("=======测试自定义重试策略：")
    result2 = graph2.invoke({"result": ""})
    print("最终结果：",result2)

    print("============案例3：黑名单异常不重试 演示================")
    builder3 = StateGraph(State)
    builder3.add_node("value_error_vall",
                      value_error_call,
                      retry_policy=RetryPolicy(max_attempts=3))

    builder3.add_edge(START,"value_error_vall")
    builder3.add_edge("value_error_vall",END)
    graph3 = builder3.compile()
    result3 = graph3.invoke({"result": ""})
    print("最终结果：",result3)

if __name__ == '__main__':
    run_demo()