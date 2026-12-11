#通过tool的参数修改属性
from langchain_core.tools import tool

#使用个装饰器 定义函数 模拟查询天气
@tool
def get_weather(city_name:str)->str:
    """
    :param city_name: 要查询天气的城市名字，字符串类型
    :return:
    """
    weather_data={
        "北京":"晴天，28°C",
        "上海":"多云，26°C",
        "广州":"小雨，31°C"
    }
    result = weather_data.get(city_name, f"暂时没有：{city_name} 的天气数据！！！")
    return f"{city_name}： 今日天气：{result}"

#手动修改工具对象属性
get_weather.name="query_city_weather"

#手动覆盖工具的描述 不再使用函数内部的文档字符串
get_weather.description="根据城市名称，查询该城市今日天气、用户询问某个城市的天气的时候调用此工具。"

if __name__ == '__main__':
    print("工具名称：",get_weather.name)
    print("工具描述：",get_weather.description)
    print("工具参数：",get_weather.args)

    print("=========================")
    output = get_weather.invoke({"city_name": "上海"})
    print(output)