import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def run_tool_client():
    url="http://127.0.0.1:8888/tool/mcp"
    headers={"Authorization":"Bearer sk-zhangsan"}

    async with streamablehttp_client(url,headers) as (read,write,_):
        async with ClientSession(read,write) as session:
            await session.initialize()
            #列出这个服务暴露的全部工具
            tool_list = await session.list_tools()
            print(tool_list)
            print()

            call_result = await session.call_tool("add", {"a": 10, "b": 20})
            print(call_result)
            print()

if __name__ == '__main__':
    asyncio.run(run_tool_client())