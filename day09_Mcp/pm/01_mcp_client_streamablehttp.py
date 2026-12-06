import asyncio

from mcp import ClientSession
#它专门用来链接使用streamable-http协议的mcp网络服务，内部封装http厂里娜姐、请求相应处理
from mcp.client.streamable_http import streamablehttp_client


async  def streamablehttp_run():
    #1.定义uri变量 添写mcp服务端的访问地址
    url="http://127.0.0.1:8000/mcp"
    #2.定义请求投 模拟令牌身份验证L
    headers={"Authorization":"Bearer sk-zhangsan"}
    #定义上下文管理器 调用streamable_client 传入服务地址和请求投
    async with streamablehttp_client(url,headers=headers) as (read,write,_):
        #拿到读写数据流之后，实例化整个clientsession会话对象
        async with ClientSession(read,write) as session:
            #1.初始化
            await session.initialize()
            #2.调用工具
            tools = await session.list_tools()
            print(tools)
            print()

            call_res =await session.call_tool("sums", {"a": 100, "b": 20})
            print(call_res)
            print()

            #3.读取资源相关的
            resources =await session.list_resources()
            print(resources)
            print()

            read_res =await session.read_resource("greeting://default")
            print(read_res)
            print()

            #调用提示词模版：
            prompts = await  session.list_prompts()
            print(prompts)
            print()

            get_res = await session.get_prompt("greet_user", {"name": "zhangsan"})
            print(get_res)
            print()

asyncio.run(streamablehttp_run())