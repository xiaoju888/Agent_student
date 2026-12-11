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

llm = init_chat_model(
    model="deepseek-flash",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL"),
    # 关闭随机性，每次运行输出内容一样
    temperature=0
# , reasoning=False
)

embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

vecotor_db = Chroma(collection_name="agent_long_memory", embedding_function=embeddings,
                persist_directory="./agent_memory_db")

retriever = vecotor_db.as_retriever(search_kwargs={"k": 2})


#1.预先写入长期记忆=======
memory_facts=[
    "用户是王老师，是AI讲师，主讲langchain、agent和长期记忆",
    "王老师写代码案例，要求代码带有详细注释，适合课堂教学"
]

#判断长期记忆里面有没有数据 只有空库 才写入
#目的：脚本每运行一次就会执行add_texts 不加判断会把重复写入童颜的记忆
if not vecotor_db.get()["ids"]:
    vecotor_db.add_texts(memory_facts)
    print("长期记忆，为空，已写入2条记忆！！！")
else:
    print("长期记忆已经有数据，直接复用。重启程序记忆不丢失！！！")


#定义agent工具
@tool
def code_example_tool(topic:str)->str:
    """生成代码案例工具，输入主题，返回简单代码"""
    return f"教学代码案例：主题：{topic} 附带详细注释，适合上课演示！！！"

tools=[code_example_tool]


#自定义提示词，注入检索到的长期记忆
prompt = PromptTemplate.from_template("""
[长期记忆背景]
{long_memory}
你是教学助手Agent，请结合上面的长期记忆，用中文回答用户的问题，
你可以使用以下工具
{tools}
请严格按照下面的格式输出，不要写代码块，不要写多余的解释
Thought：思考下一步该做什么
Action：工具名称 只能是[{tool_names}] 中的一个
Action Input：传给工具的输入内容
Observation：我已经按到结果了
Final Answer：对用户问题的最终回答
规则：
1.每轮只写一行Thought：开头的内容，不要写代码块和无关解释。
2.长期记忆已经有答案的时，不要调用工具，直接写Thought和Final Answer：。
3."Final Answer:" 必须原样写英文这四个字，后面用中文回答。
4. Final Answer 要用肯定的好语气，把长期记忆里的信息说完整，比如说：用户是谁，讲什么课，称呼用户为"您"，不要反问用户

Question：{input}
Thought：{agent_scratchpad} 
""")

#构建agent
agent = create_react_agent(llm, tools, prompt)

#agent执行 负责驱动agent循环、思考、选工具、调用工具、拿到结果、继续思考
agent_executor = (agent=agent, tools=tools, verbose=True, handle_parsing_errors=True, max_iterations=3)

#deepseek-r1:7b 属于小模型 格式执行不够稳

#执行agent任务 访问长期记忆
user_task="你还记得我是谁吗？我主要讲什么课？"
print("===agent执行前，search检索抢七记忆======")
memory_docs = retriever.invoke(user_task)
long_memory_text = "\n".join([doc.page_content for doc in memory_docs])
print("检测到的长期记忆“：\n",long_memory_text,"\n")

result = agent_executor.invoke({"input": user_task, "long_memory": long_memory_text})

print("====Agent最终返回的结果========")
print(result["output"])