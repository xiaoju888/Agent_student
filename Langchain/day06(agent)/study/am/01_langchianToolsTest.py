from langchain_core.tools import tool


#使用装饰器
@tool
def add_two_numbers(a:int, b:int) -> str:
    """
        计算两个整数相加的结果
        用户需要做两束加法运算的时候调用工具
        参数a： 第一个参数
        参数b： 第二个参数
    """
    total = a+b
    return "加法的计算结果：{0} + {1} = {2}".format(a,b,total)

if __name__ == "__main__":
    print("工具的名称：", add_two_numbers.name)
    print("工具的描述：", add_two_numbers.description)
    print("工具的参数信息:", add_two_numbers.args)


    print("------------------------------")
    result = add_two_numbers.invoke({"a":"88","b":"22"})


    print(result)