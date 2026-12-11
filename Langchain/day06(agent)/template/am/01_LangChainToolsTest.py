#1.导包
from langchain_core.tools import tool

#使用装饰器
@tool
def add_tow_numbers(a:int, b:int) -> str:
    """
    计算两个整数相加的结果
    用户需要做两数加法运算的时候调用工具
    参数a：第一个参数
    参数b：第二个参数
    """
    total = a + b
    return f"加法的计算结果：{a} + {b} = {total} "

if __name__ == '__main__':
    print("工具的名称：",add_tow_numbers.name)
    print("工具的描述：",add_tow_numbers.description)
    print("工具的参数信息：",add_tow_numbers.args)

    print("---------------------------------")
    output = add_tow_numbers.invoke({"a": 88, "b": 12})
    print(output)
    # output2 = add_tow_numbers.invoke(10,20)
    # print(output2)
    # output3 = add_tow_numbers(10, 20)
    # print(output3)
    