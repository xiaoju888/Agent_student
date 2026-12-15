from langchain.tools import tool
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_mcp_adapters.client import MultiServerMCPClient
import asyncio
import os
from dotenv import load_dotenv
load_dotenv()
#1.初始化大模型实例
llm = init_chat_model(model="deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL"),
                        api_key=os.getenv("DEEPSEEK_API_KEY"))

#2.领域子agent  路线规划专家
#作用：负责联网搜索MCP，专门处理路线的查询
class CarSubAgent:
    """高德地图 子agent专家"""
    #类构造函数吗，实例化对象是自动执行
    #构造函数 只做内存变量初始化 不写网络IO、文件IO
    #原因1：init是同步方法 不能异步操作
    #原因2：构造函数阻塞会导致对象创建变慢 不利于依赖注入、单元测试
    def __init__(self):
        self.client = MultiServerMCPClient({"amap": {"transport": "streamable_http",
                                                    "url": "https://ws-hkcnw21lzda3jmw5.cn-beijing.maas.aliyuncs.com/api/v1/mcps/amap-maps/mcp",
                                                    "headers": {
                                                        "Authorization": "Bearer sk-ws-H.XMLPDXE.5hGc.MEQCIDtALMrLlJv3GuQoHzihOqt5dfPZImgBb-RG6W0j8KiPAiAzSkzUQbvEKS_q99WmSk_pO3oNMWrJO_JMdwJj0IPChw"}}})

        self.tools=None
        self.agent=None

    #自定义异步初始化方法：
    async  def init(self):
        #异步发起MCP握手，拉取远端服务全部工具定义
        self.tools = await  self.client.get_tools()

        #创建高德地图领域子agent
        self.agent = create_agent(
            model=llm,
            tools=self.tools,
            # 系统提示词 作用：
            # 1.角色设定，明确身份是路线专家
            # 2.能力边界防火墙，强制他只处理路线问题，防止大模型越权取回答星座、订票 不属于自己的领域的问题
            system_prompt="你是[路线专家]，只能使用高德工具查询路线信息"
        )
    #实现__call__魔术方法 类的实例可以像普通函数一样 直接 实例名(参数)调用
    async def __call__(self,input:str)->str:
        resp = await self.agent.ainvoke({"messages": [{"role": "user", "content": input}]})
        return resp["messages"][-1].content

#领域自agent2
class HotelSubAgent:
    def __init__(self):
        self.client = MultiServerMCPClient({"amap": {"transport": "streamable_http",
                                                    "url": "https://ws-hkcnw21lzda3jmw5.cn-beijing.maas.aliyuncs.com/api/v1/mcps/amap-maps/mcp",
                                                    "headers": {
                                                        "Authorization": "Bearer sk-ws-H.XMLPDXE.5hGc.MEQCIDtALMrLlJv3GuQoHzihOqt5dfPZImgBb-RG6W0j8KiPAiAzSkzUQbvEKS_q99WmSk_pO3oNMWrJO_JMdwJj0IPChw"}}})

        self.tools=None
        self.agent=None

    async def init(self):
        self.tools = await self.client.get_tools()
        self.agent = create_agent(model=llm, tools=self.tools, system_prompt="你是[酒店专家]，专门查询酒店相关服务")

    async def __call__(self,input:str)->str:
        resp = await self.agent.ainvoke({"messages": [{"role": "user", "content": input}]})
        return resp["messages"][-1].content

#实例化子agent
# @创建agent实例
car_subagent = CarSubAgent()
hotel_sub_agent = HotelSubAgent()

#子agent  工具适配器层 把类实例包装成主管能识别到的tool对象
@tool
async  def web_car_expert(input:str)->str:
    """
    路线规划专家子agent
    能力：查询路线、路线规划、周边搜
    """
    return await car_subagent(input)

@tool
async def hotel_expert(input:str)->str:
    """
    酒店查询专家子agent
    能力：查询酒店价格、服务、房源信息
    """
    return await hotel_sub_agent(input)

#顶层主管
supervisor_agent = create_agent(model=llm, tools=[web_car_expert, hotel_expert], system_prompt="""
    你是总协调主管Supervisor，不能直接调用底层MCP工具，只能委派任务交给下面两个专家：
    1.web_car_expert：联网搜索、路线规划
    2.hotel_expert：查询周边搜
    执行规则：
    1.拆解用户需求，依次委派任务；
    2.先查询路线，根据路线结果返回周边情况；
    3.汇总两个子Agent返回的信息，整理成完整的答案回答用户；
    4.指令清晰，不要一次性并发多个任务。
    """)
#程序异步入口
async def main():
    await car_subagent.init()
    await hotel_sub_agent.init()

    user_query="从郑州到许昌的路线是什么"

    print("======监督者多agent运行日志----------")
    async for chunk in supervisor_agent.astream(
            {
                "messages":[{"role":"user","content":user_query}]
            }
    ):
        #只处理模型输出分片 过滤掉用具调用分片 、元数据分片
        #1.model:分片 大模型生成的文本内容 是我们要展示给用户看的
        #2.tools分片：工具调用、工具返回原始数据，结构复杂的字典，
        if "model" in chunk:
            msg_list = chunk["model"]["messages"]
            last_msg = msg_list[-1]
            text = last_msg.content.strip()
            if text:
                print(text,end="")

if __name__ == '__main__':
    asyncio.run(main())