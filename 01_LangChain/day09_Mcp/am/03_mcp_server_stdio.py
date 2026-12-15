from mcp.server.fastmcp import FastMCP
from prompt_toolkit import styles

#1.实例化FastMCP这个类 得到mcp服务对象
mcp = FastMCP("Demo")

#2.定义装饰器 把普通的python函数 变成mcp工具
@mcp.tool()
def add(a:int, b:int) -> int:
    return a+b

#3.定义装饰器，用来注册MCP资源
#什么叫MCP资源？
#资源就是一段可以被客户端读取到的数据、文本、文件内容，客户端通过uri地址访问资源
@mcp.resource("greeting://default")
def get_greeting()->str:
    return "hello from static resource"

#3.定义装饰器，注册MCP提示词模版
@mcp.prompt()
def geet_user(name:str,style:str="friendly")->str:
    styles={
        "friendly":"写一句友善的问候",
        "formal":"写一句正式的问候",
        "casual":"写一句轻松的问候"
    }
    return f"为{name}{styles.get(style,styles['friendly'])}"

if __name__ == '__main__':
    mcp.run(transport="stdio")