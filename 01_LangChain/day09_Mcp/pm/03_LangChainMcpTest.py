import asyncio

from langchain_mcp_adapters.client import MultiServerMCPClient

#1.定义异步测试函数
async def demo_test_mcp():
    #创建mcp哦客户端实例对象
    client = MultiServerMCPClient({
        "WebSearch": {
            # 传输方式：代表走http协议访问远程服务
            # MCP支持多种：hhtp、stdio、sse
            "transport": "http",
            "url": "https://ws-hkcnw21lzda3jmw5.cn-beijing.maas.aliyuncs.com/api/v1/mcps/amap-maps/mcp",
            "headers": {
                "Authorization": "Bearer sk-ws-H.XMLPDXE.5hGc.MEQCIDtALMrLlJv3GuQoHzihOqt5dfPZImgBb-RG6W0j8KiPAiAzSkzUQbvEKS_q99WmSk_pO3oNMWrJO_JMdwJj0IPChw"}
        }
    })
    #获取mcp工具
    tools = await client.get_tools()

    print(f"获取工具数量：{len(tools)}")

    #循环遍历所有拿到的mcp工具 把每一个工具名字打印输出
    for t in tools:
        print(f"MCP工具名称：{t.name}")

if __name__ == "__main__":
    asyncio.run(demo_test_mcp())