import asyncio
from langgraph.prebuilt import create_react_agent
from langchain.chat_models import init_chat_model
from langchain_mcp_adapters.client import MultiServerMCPClient
from openai import base_url
import os
from dotenv import load_dotenv
load_dotenv()

#1.定义异步主函数：所有MCP、大模型调用 都是异步逻辑
async  def main():
    #1.创建MCP多服务客户端对象
    mcp_client = MultiServerMCPClient({"amap": {"transport": "streamable_http",
                                                "url": "https://ws-hkcnw21lzda3jmw5.cn-beijing.maas.aliyuncs.com/api/v1/mcps/amap-maps/mcp",
                                                "headers": {
                                                    "Authorization": "Bearer sk-ws-H.XMLPDXE.5hGc.MEQCIDtALMrLlJv3GuQoHzihOqt5dfPZImgBb-RG6W0j8KiPAiAzSkzUQbvEKS_q99WmSk_pO3oNMWrJO_JMdwJj0IPChw"}}})
    #2.异步拉去mcp服务内所有可用工具
    tools = await mcp_client.get_tools()
    for tool in tools:
        #打印工具+工具功能描述 方便我们看MCP提供了哪些能力
        print(f" --{tool.name}：{tool.description}")

    #3.通过统一接口初始化大模型
    llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                            api_key=os.getenv("DEEPSEEK_API_KEY"))
    #4.创建智能体：
    agent = create_react_agent(llm, tools)

    print("=========5.开始提问==========")
    result = await agent.ainvoke({"messages": [
        {"role": "system", "content": "你是智能助手，可以调用高德地图工具规划路线，查询地理位置信息。。。"},
        {"role": "user", "content": "从郑州到秦皇岛的路线，帮我规划一下"}]})

    print("===================最终回答-------------")
    print(result["messages"][-1].content)

if __name__ == '__main__':
    asyncio.run(main())
