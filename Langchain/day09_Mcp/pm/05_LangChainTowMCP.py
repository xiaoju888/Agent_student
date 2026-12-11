import asyncio
from langgraph.prebuilt import create_react_agent
from langchain.chat_models import init_chat_model
from langchain_mcp_adapters.client import MultiServerMCPClient
import os
from dotenv import load_dotenv
load_dotenv()
async def main():
    #1.实例化MCP客户端
    mcp_client = MultiServerMCPClient({"amap": {"transport": "streamable_http",
                                                "url": "https://ws-hkcnw21lzda3jmw5.cn-beijing.maas.aliyuncs.com/api/v1/mcps/amap-maps/mcp/",
                                                "headers": {
                                                    "Authorization": "Bearer sk-ws-H.XMLPDXE.5hGc.MEQCIDtALMrLlJv3GuQoHzihOqt5dfPZImgBb-RG6W0j8KiPAiAzSkzUQbvEKS_q99WmSk_pO3oNMWrJO_JMdwJj0IPChw"
                                                }}
                                       ,
                                       "car_data": {"transport": "streamable_http",
                                                "url": "https://ws-hkcnw21lzda3jmw5.cn-beijing.maas.aliyuncs.com/api/v1/mcps/market-cmgjmcp00074976/mcp/",
                                                "headers": {
                                                    "Authorization": "Bearer sk-ws-H.XMLYPXR.BEyk.MEUCIQDSzolZtSNLCDqyZha8pHtOyMelrAmPjXhE2seYSj2iIAIgfsjI_Y7LnuR5E88J_VHSJm8RBhLkCTUEiYFj3vMaVRc"
                                                } }})

    #拉取多路MCP全部工具定义
    tools = await mcp_client.get_tools()

    llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                            base_url=os.getenv("DEEPSEEK_BASE_URL"))

    #构建智能体
    agent = create_react_agent(llm, tools)

    #发起异步对话：
    print("===========发起提问=============")
    result = await agent.ainvoke({"messages": [
        {"role": "system", "content": "你是智能助手，可以调用多个工具查询信息。"},
        {"role": "user","content": "帮我规划一条从郑州到山海关的自驾游路线？开车如何不违规、不违法"}]})
    print("==========最终回答==============")
    print(result["messages"][-1].content)

if __name__ == '__main__':
    asyncio.run(main())