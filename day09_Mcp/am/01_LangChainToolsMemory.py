from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
import os
from langchain_core.prompts import PromptTemplate
from langchain_classic.agents import create_react_agent,AgentExecutor
from langchain_core.tools import tool

load_dotenv(verbose=True)

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#实例化本地嵌入模型：
embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

vector_db = Chroma(collection_name="tool_lang_memory", embedding_function=embeddings, persist_directory="./tool_memory_db")

retriever = vector_db.as_retriever(search_kwargs={"k": 2})


#1.封装长期记忆工具
@tool
def memory_search_tool(query:str)->str:
    """
    长期记忆查询工具，在长期记忆库检索相关历史记忆
    参数query：用户想要查询的问题
    返回：检索到的记忆工具
    """
    docs = retriever.invoke(query)
    if not docs:
        return "没有查询到相关的长期记忆。......"
    #把多条长期记忆拼成一段字符串返回给agent
    res_text = "\n".join([doc.page_content for doc in docs])
    return f"从长期记忆中查到的信息：\n{res_text}"

#定义装饰器 定义记忆保存工具
@tool
def memory_save_tool(fact:str)->str:
    """
    长期记忆保存工具，把重要的事实存入长期进一
    参数fact：需要长期保存的事实信息
    """
    vector_db.add_texts([fact])
    return f"已经将事实存入长期记忆：{fact}"


tools = [memory_search_tool, memory_save_tool]

vector_db.add_texts(["用户是张老师，AI讲师，授课内容是langchain全套记忆体系"])

#创建agent
#使用提示词模版
# react_prompt = PromptTemplate.from_template("""
# 尽可能回答下面的问题，你可以使用如何工具：
# {tools}
# 请严格按照下面格式输出：
# Question：需要你回答的输入问题
# Thought：你要思考接下来该做什么
# Action：要调用的工具，必须是 [{tool_names}] 里面的其中一个
# Action Input：调用这个工具函数
# Observation：工具返回的结果
# ...(this Thought/Action/Action Input/Observation can repeat N times)
# Thought：我现在已经知道最终答案了
# Final Answer：原始问题的最终答案
#
# Question：{input}
# Thought：{agent_scratchpad}""")

# 定义正确的 ReAct Prompt 模板
react_prompt = PromptTemplate.from_template("""
你是一个智能助手，可以使用以下工具来回答问题。

可用工具列表及描述：
{tools}

可用工具名称列表（Action 必须从以下名称中选择）：
{tool_names}

请严格按照以下格式进行思考和行动，不要输出任何多余的解释性文字：

Question: 用户输入的问题
Thought: 我应该做什么？
Action: 工具名称 (必须是 [{tool_names}] 中的一个)
Action Input: 工具的输入参数 (JSON 格式)
Observation: 工具返回的结果
... (可以重复 Thought/Action/Action Input/Observation 步骤)
Thought: 我现在知道最终答案了
Final Answer: 对原始问题的最终回答

---
以下是一个示例：
Question: 北京今天天气如何？
Thought: 我需要查询北京的天气信息。
Action: get_weather
Action Input: {{"city": "北京"}}
Observation: 北京今天晴朗，气温25度。
Thought: 我现在知道了北京的天气。
Final Answer: 北京今天天气晴朗，气温25度。
---

现在，开始处理用户的问题：

Question: {input}
{agent_scratchpad}""")

agent = create_react_agent(llm, tools, react_prompt)

agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, handle_parsing_errors=True)

print("=============任务1：agent调用memory_search_tool 查询长期记忆....")
res1 = agent_executor.invoke({"input": "帮我查一下，长期记忆里面关于用户身份的信息"})
print("Agent输出：",res1["output"])

print("=============任务2 ：agent调用memory_save_tool 写入新的长期记忆=======")
res2 = agent_executor.invoke({"input": "把这条消息写入长期记忆，张老师上课会演示agent工具读写长期记忆案例"})
print("Agent输出：",res2["output"])

print("============ 任务3：再次调用查询工具，验证刚刚写入的记忆=========")
res3 = agent_executor.invoke({"input": "查询记忆里张老师上课演示什么案例"})
print("Agent输出：",res3["output"])