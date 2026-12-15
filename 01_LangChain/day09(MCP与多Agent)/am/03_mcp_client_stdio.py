import asyncio
from mcp.client.stdio import stdio_client
from mcp import ClientSession,StdioServerParameters

#1.定义补函数
async def stdio_run():
    server_parameters = StdioServerParameters(command="python", args=["03_mcp_server_stdio.py"])
    #定义上下文管理器 调用stdio_client
    async with stdio_client(server_parameters) as(read, write):
        async with ClientSession(read, write) as session:
            #1.初始化握手
            await session.initialize()
            #调用工具
            tools = await session.list_tools()
            print(tools)
            print()

            call_res = await session.call_tool("add", {"a": 1, "b": 2})
            print(call_res)
            print()

            #3.资源相关演示：列出服务器所有可用的资源
            resources = await session.list_resources()
            print(resources)
            print()

            #根据uri读取地址资源内容
            read_res = await session.read_resource("greeting://default")
            print(read_res)
            print()

            #3.提示词模版演示：
            prompts = await session.list_prompts()
            print(prompts)
            print()

            get_res = await session.get_prompt("geet_user", {"name": "Jack"})
            print(get_res)
            print()

asyncio.run(stdio_run())