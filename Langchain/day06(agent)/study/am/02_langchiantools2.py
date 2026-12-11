"""
    description : "通过tool的参数修改属性"
"""

from langchain_core.tools import tool

@tool
def get_weather(city_name : str) -> str:
    """
        :param   city_name : 要查询的天气城市名称， str 类型
        :return 返回 str类型
    """
    weather_data = {
        "北京": "晴天，28℃",
        "上海": "多云，26℃",
        "广州": "小雨，31"
    }
    result = weather_data.get(city_name,"")
    if result:
            return "{0}城市：今日天气{1}".format(city_name,result)
    return f"暂时没有：{city_name} 的天气数据！！！"

#手动修改工具对象属性
get_weather.name = "query_city_weather"

#手动覆盖工具的描述， 不在使用函数内部的文档字符串
get_weather.description = "根据城市名称，查询该城市今日天气，用户询问摸个城市的天气的时候调用这个工具"


if __name__ == "__main__":
    print("工具名称",get_weather.name)
    print("工具描述",get_weather.description)
    print("工具参数",get_weather.args)

    print("=====================")
    result = get_weather.invoke({"city_name":"上海"})
    print(result)
    print(type(result))