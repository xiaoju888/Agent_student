import uvicorn
from fastapi import FastAPI
#这是python的标准库，我们要用它提供异步上下文管理器
import contextlib
from mcp.server.fastmcp import FastMCP

#创建多个实例
tool_mcp = FastMCP("tool server")
resource_mcp = FastMCP("resource server")
prompt_mcp = FastMCP("prompt server")


#1.注册工具
@tool_mcp.tool()
def add(a:int,b:int)->int:
    """加法工具，对外提供调用"""
    return a+b

#resource_mcp 注册资源
@resource_mcp.resource("greeting://default")
def get_greeting()->str:
    return "Hello World static resource"

@prompt_mcp.prompt()
def greet_user(name:str,style:str="friendly")->str:
    styles={
        "friendly":"写一句友善的问候",
        "formal":"写一句正式的问候",
        "casual":"写一句轻松的问候"
    }
    return f"为{name}{styles.get(style,styles["friendly"])}"

#定义异步声明周期 上下文
#fastapi的lifespan生命周期 就是用来处理应用启动前、关闭后的初始化和销毁工作
@contextlib.asynccontextmanager
async def lifespan(app : FastAPI):
    async with contextlib.AsyncExitStack() as stack:
        await stack.enter_async_context(tool_mcp.session_manager.run())
        await stack.enter_async_context(resource_mcp.session_manager.run())
        await stack.enter_async_context(prompt_mcp.session_manager.run())
        #定义声明周期分割点
        yield
#实例化fastapi主应用对象


app = FastAPI(lifespan=lifespan)

app.mount("/tool",tool_mcp.streamable_http_app())
app.mount("/resource",resource_mcp.streamable_http_app())
app.mount("/prompt",prompt_mcp.streamable_http_app())


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8888)