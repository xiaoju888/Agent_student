from langchain.chat_models import init_chat_model
from langchain_core.messages import ToolMessage,HumanMessage
from langchain_core.tools import tool
import os
from dotenv import load_dotenv


load_dotenv()

#自定义工具，模拟城市查询天气
@tool
def get_weather(city_name:str)->str:
    """
    :param city_name: 要查询的城市的名字，字符串类型
    :return:
    """
    weather_data = {
        "北京":"晴天，26℃",
        "上海":"多云，25℃",
        "广州":"小雨，18℃"
    }

    result = weather_data.get(city_name)
    if result:
        return "{}城市：今日天气{}".format(city_name,result)
    return "{}城市，今日暂无天气预报".format(city_name)


if __name__ == "__main__":
    # 1.初始化大模型
    llm_ai = init_chat_model(
        model = "deepseek-flash",
        api_key = os.getenv("DEEPSEEK_API_KEY"),
        base_url = os.getenv("DEEPSEEK_BASE_URL"),                                 
        timeout = 30,
        max_retries = 2
    )

    #把我们定义好的工具添加进列表
    tool_list = [get_weather]
    #将工具绑定到大模型上
    llm_ai = llm_ai.bind_tools(tool_list) 
    #使用消息列表 完整对话上下文
    messages = [
        HumanMessage(content = "帮我查询一下三亚的天气怎么样，顺便告诉我适不适合出门散步？")
    ]
    print("---------1给大模型发送用户提问：")
    response1 = llm_ai.invoke(messages)
    print(response1)
    print("respnose1:tool_calls",response1.tool_calls)
