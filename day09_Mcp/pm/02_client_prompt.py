import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def run_prompt_client():
    url="http://127.0.0.1:8888/prompt/mcp"
    headers={}

    async with streamablehttp_client(url,headers) as (read,write,_):
        async with ClientSession(read,write) as session:
            await session.initialize()

            prompt_list = session.list_prompts()
            print(prompt_list)

            prompt_result = await session.get_prompt("greet_user", {"name": "zhangsan", "style": "formal"})
            print(prompt_result)

if __name__ == '__main__':
    asyncio.run(run_prompt_client())