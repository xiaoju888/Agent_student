from langchain_core.tools import tool
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage ,ToolMessage
import os
from dotenv import load_dotenv

load_dotenv(verbose=True)

#1.自定义工具，模拟查询城市天气
@tool
def get_weather(city_name:str)->str:
    """
    :param city_name: 要查询的城市的名字，字符串类型
    :return:
    """
    weather_data={
        "北京":"晴天，26°C",
        "哈尔滨":"阴天，-10°C",
        "三亚":"晴天，32°C"
    }
    result = weather_data.get(city_name, f"暂时没有：{city_name} 的天气数据")
    return f"{city_name} 今日天气 {result}"

if __name__ == '__main__':
    #1.初始化大模型客户端
    llm = init_chat_model(model="deepseek-flash",
                          api_key=os.getenv("DEEPSEEK_API_KEY"),
                          base_url=os.getenv("DEEPSEEK_BASE_URL")
                          )
    #把我们定义好的工具放进列表
    tool_list=[get_weather]
    #将工具绑定到大模型上
    llm_with_bind = llm.bind_tools(tool_list)

    #使用消息列表 完整对话上下文
    messages=[
        HumanMessage(content="帮我查一下三亚的额天气怎么样，顺便告诉我适不适合出门散步？")
    ]

    print("============1. 给大模型发送用户的提问：")
    resp1 = llm_with_bind.invoke(messages)
    print(f"模型context文本：{resp1.content}")
    print(f"模型tool_calls：{resp1.tool_calls}")

    #判断 如果tool_call 不为空 代表大模型决定要调用工具
    if resp1.tool_calls:
        tool_call_item = resp1.tool_calls[0]
        tool_name = tool_call_item["name"]
        tool_args = tool_call_item["args"]
        tool_call_id = tool_call_item["id"]

        print(f"大模型要求调用工具：{tool_name}。参数“：{tool_args}")

        tool_mapping = {t.name: t for t in tool_list}
        select_tool = tool_mapping[tool_name]
    tool_out = select_tool.invoke(tool_args)
    print(f"工具执行的返回结果：{tool_out}")


    print("================消息上下文  agent多轮调用的核心==============")
    messages.append(resp1)
    #TOmessage工具消息 把工具运行到的结果交给大模型
    messages.append(
        ToolMessage(content=tool_out,tool_call_id=tool_call_id)
    )

    print("=-==============2.把工具结果重新交给大模型 生成最终的回答")
    resp2=llm_with_bind.invoke(messages)
    print(f"大模型最终输出：\n{resp2.content}")