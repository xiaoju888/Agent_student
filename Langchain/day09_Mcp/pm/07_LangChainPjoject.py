"""
需求：
1.支持加载企业文档，把文档切分，存入向量数据库
2.用户输入问题，先去知识库检索相关片段，作为上下文交给大模型
3.使用prompt提示词，控制大模型输出格式，并且解析大模型返回结果
4.使用chain 串联[检索->拼接提示词->调用大模型] 流程
5.增强agent的恩里，当用户问题幻额外计算的时候，agnet自动选择调用工具，普通知识问题走RAG问答
6.整体框架基于langchain去做
"""
#1.基础工具包：
from dotenv import load_dotenv
import os
#用来生成脚本所在目录的绝对路径
#解决：从不同目录启动脚本 找不到文件的问题
from pathlib import Path

#2.modelIO 大模型输入输出模块
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

#3.链模块 chains
from langchain_core.runnables import RunnablePassthrough

#4.检索模块
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma

#5.智能代理模块 agents
from langchain_core.tools import tool
from langchain_classic.agents import create_openai_tools_agent,AgentExecutor
#1。环境初始化
load_dotenv(verbose=True)
#计算当前脚本所在的绝对路径 作为项目基础目录
BASE_DIR = Path(__file__).resolve().parent

#2.模型初始化
llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"), temperature=0)
embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")


#3.RAG问答提示词模版
rag_prompt = ChatPromptTemplate.from_template("""
那你是企业内部知识库助手，请严格基于下面的文档内容文档用户问题。
如果文档里面没有相关内容，直接回答：【知识库暂无该内容，无法回答】，不要编造信息。
文档参考内容：
{context}

用户问题：{question}
""")

output_parser = StrOutputParser()

#3.知识库构建模块
def build_knowledge_base():
    """
    构建向量知识库完整流程：加载文档->分隔文本->向量化->存入向量库
    工程优化：检测到已有向量库则直接加载，避免重复嵌入浪费资源
    """
    print("======正在构建企业支持库---------------")
    loader = TextLoader(str(BASE_DIR / "company.txt"), encoding="utf-8")
    documents = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)

    split_docs = text_splitter.split_documents(documents)
    print(f"文档切分完成，一共得到：{len(split_docs)} 个文本块！！！")
    persist_dir = str(BASE_DIR / "chroma_db")

    if os.path.exists(persist_dir):
        print("检索到已有向量库，直接加载，跳过重复构建！！！")
        vector_db = Chroma(persist_directory=persist_dir, embedding_function=embeddings)

    else:
        vector_db = Chroma.from_documents(documents=split_docs, embedding=embeddings,
                                               persist_directory=persist_dir, )

        print("知识库已经构建完成！！！向量保存到chroma_db文件夹\n")

    #向量转换成检索器
    retriever = vector_db.as_retriever(search_kwargs={"k": 2})
    return retriever


retriever = build_knowledge_base()

#3.大模块：构建rag检索链
rag_chain=(
    {"context":retriever| (lambda docs:"\n\n".join(d.page_content for d in docs)),
     "question":RunnablePassthrough()}
    | rag_prompt
    | llm
    | output_parser

)

#4.大模块：智能代理模块
@tool
def add_math(expression:str):
    """
    数学计算工具，当用户问数学计算类问题，agent自动调用这个函数
    参数expression：数学表达式字符串，例如："10+20*5"
    """
    print(f"========agent调用计算工具：表达式：{expression}==========")
    result = eval(expression, {"__builtins__": {}}, {})
    return f"计算结果：{result}"

#定义第二个工具 知识库问答工具
@tool
def query_company_knowledge(question:str):
    """
    企业知识库问答工具，用户询问公司制度、员工手册、内部资料的时候调用
    参数question：用户想知识库提出的问题
    """
    print(f"=====agent调用知识库RAG工具，用户问题：{question}======")
    answer = rag_chain.invoke(question)
    return answer

tools=[add_math,query_company_knowledge]

#创建agent的提示词模版
agent_prompt = ChatPromptTemplate.from_messages(
    [("system", "你是企业只能助手，有两个工具。知识库问题调用query_company_knowledge；数学计算调用add_math"),
     ("user", "{input}"), ("placeholder", "{agent_scratchpad}")])

agent = create_openai_tools_agent(llm, tools, agent_prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

if __name__ == '__main__':
    print("===========企业知识库整问答助手启动成功==================")
    print("=======可以提问：公司请假制度是什么？或者 计算 20*30*13\n输入exit退出程序\n")

    #循环接受用户的输入 持续的交互
    while True:
        user_input = input("请输入你的问题：")
        if user_input.lower() == "exit":
            print("程序退出！！！")
            break
        resp = agent_executor.invoke({"input": user_input})
        print(f"\n[回答]：{resp["output"]}\n")

#可视化 不用学前端那些东西
#streamlit
#vanna