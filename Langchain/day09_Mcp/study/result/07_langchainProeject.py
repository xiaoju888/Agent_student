"""
需求：
1.支持加载企业文档，把文档切分，存入向量数据库
2.支持用户输入问题，先去知识库检索相关片段，作为上下文交给大模型
3.使用prompt提示词，控制大模型输出格式，并且解析大模型返回结果
4.使用langchain串联[检索->拼接提示词->调用大模型]的流程
5.增强agent的，当用户问题有额外计算功能需求是，agent自动选择调用工具2，普通企业的知识问题走RAG检索回答
6.整体框架给予langchain框架去做
"""
# 1.基础工具包
from dotenv import load_dotenv
import os
from pathlib import Path

#2. model IO  大模型输入输出模块
from langchain.chat_models import init_chat_model
from langchain.agents import AgentState
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

#3. 链模块 chain
from langchain_core.runnables import RunnablePassthrough

#4.检索模块
from langchain_community.document_loaders import TextLoaders
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma

#5.智能代理模块 agents
from langchain_core.tools import tool
from langchain_classic.agents import create_openai_tools_agent,AgentExecutor

# 1. 加载env环境 以及设置脚本的绝对路径
load_dotenv()

BASE_DIR = Path(__file__).reslove().parent

#2. 初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2,
    temperature = 0
)

# 3.嵌入模型实例化
embeddings = OllamaEmbeddings(
    model = "beg-m3",
    base_url = "http://localhost:11434"
)

# 4.RAG问答提示词模板
rag_prompt = ChatPromptTemplate.from_template("""
你是企业内部的知识库助手，请严格基于下面的文档内容回答用户的问题，
如果文档里面没有相关的知识，请直接回答：【知识库暂未该内容，无法回答】，不要编造信息。
文旦参考内容：
{content}

用户问题{question}
""")

# 5.字符串解释器实例化构建
output_parser = StrOutputParser()

#6. 知识库构建模块
def bulid_knowledge_base():
    """"
        构建向量知识库完整的流程：加载文档->分割文本->文本向量化->存入向量数据库
        工程优化：检测到已有向量数据库则直接加载，避免重复嵌入浪费资源
    """
    print("======正在构建企业向量知识库=====")
    loader = TextLoaders(
        str(BASE_DIR / "company.txt"),
        endcoding = "utf-8"
    )
    documents = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size = 300,
        chunk_overlap = 50,
    )
    split_docs = text_splitter.split_documents(documents)
    print("文档切分完成，一共的到：{}个文本块！".format(len(split_docs)))

    persist_dir = str(BASE_DIR/"chroma_db")

    if os.path.exits(persist_dir):
        print("检索到已有向量数据库，直接加载，跳过重复构建！！！")
        vector_db = Chroma.as_retriever(
            persist_directory = persist_dir,
            embeddings = embeddings
            documents = split_docs
        )

    else:
        vector_db = Chroma.from_documents(documents=split_docs, embedding=embeddings,
                                                        persist_directory=persist_dir, )
         
        print("知识库已经构建完成！！！向量保存到chroma_db文件夹\n")   

    #向量转换成检索器
    retriever = vector_db.as_retriever(
        search_kwargs = dict(k=2)
    )
    return retriever


#向量检索器实例化
retriever = bulid_knowledge_base()

#3. 大模块： 构建rag检索链

