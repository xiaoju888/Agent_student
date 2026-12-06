from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Demo")


#定义装饰器
@mcp.tool()
def sums(a: int, b: int) -> int:
    return a + b

@mcp.resource("greeting://default")
def get_greeting()->str:
    return "Hello World MCP Resources"

@mcp.prompt()
def greet_user(name:str,style:str="friendly")->str:
    styles={
        "friendly":"写一句友善的问候",
        "formal":"写一句正式的问候",
        "casual":"写一句轻松的问候"
    }
    return f"为{name}{styles.get(style,styles["friendly"])}"

if __name__ == '__main__':
    #用来绑定和修改http服务绑定地址和端口
    # mcp.settings.host="localhost"
    # mcp.settings.port=8080
    #默认的地址：127.0.0.1:8000
    mcp.run(transport="streamable-http")
