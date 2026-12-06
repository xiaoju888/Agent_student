import os
from dotenv import load_dotenv
from pathlib import Path
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate

#加载env环境
load_dotenv()

#定义文件相关配置
BASE_DIR = Path(__file__).resolve().parent
file_dir = BASE_DIR / "knowledge.txt"
persist_dir = str(BASE_DIR / "vector_db01")


#加载文件，读取正文字符串
with open(file=file_dir, mode="r", encoding="utf-8") as file:
    file_content = file.read()

#将正文和来源信息封装为Document列表，此时没有向量化
documents = [
    Document(
        page_content = file_content,
        metadata = {"source": file_dir.name}
    )
]

#以上加载和封装步骤，也可以使用TextLoader完成
#from langchain_community.document_loaders import TextLoader
#loader = TextLoader(file_path=str(file_dir), encoding="utf-8")
#documents = loader.load()


#配置切分器，此时还没有执行切分
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size = 280,
    chunk_overlap = 30,
    separators = ["\n\n", "\n", "！", "!", "。", "，", ",", " ", ""],
    add_start_index = True #在元数据中记录文本块在原文中的起始字符位置
)

#执行切分，返回Document列表
chunk_document = text_splitter.split_documents(documents=documents)

print("切分后文本块数量：{}".format(len(chunk_document)))
print("切分后第一个文本块的元数据：{}".format(chunk_document[0].metadata))
print("切分后第一个文本块的正文：{}".format(chunk_document[0].page_content))


#配置嵌入模型，此时还没有执行文本向量化
embeddings = OpenAIEmbeddings(
    model = "BAAI/bge-m3",
    base_url = os.getenv("EMBEDDING_BASE_URL"),
    api_key = os.getenv("EMBEDDING_API_KEY"),
    check_embedding_ctx_length = False
)

#连接或创建向量库中的指定集合
vector_db = Chroma(
    collection_name = "rag_shop", #集合可以类比MySQL中的一张表
    embedding_function = embeddings, #入库和检索时使用的嵌入模型
    persist_directory = persist_dir #本地数据持久化目录
)

#检查当前集合是否有记录，为空时执行首次入库
if not vector_db.get(limit=1)["ids"]:
    #内部执行文档向量化，并保存原文、向量、元数据和ID
    doc_ids = vector_db.add_documents(documents=chunk_document)
    print("向量知识库入库完成，写入{}个文本块。".format(len(doc_ids)))
else:
    print("当前集合已有记录，跳过本次入库。")


#创建检索器，此时只配置规则，还没有执行检索
retriever = vector_db.as_retriever(
    search_type = "similarity", #按向量相似度检索
    search_kwargs = dict(k=2) #最多返回两个文档片段
)

#初始化大模型配置
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    temperature = 0,
    timeout = 30,
    max_retries = 2
)

#定义提示词
rag_prompt = ChatPromptTemplate.from_template(
    """
        你是电商客服，请根据下面内容回答用户问题，
        严格尊师知识库资料检索，资料不足时，明确说明知识库暂无该内容，建议联系人工电商客服进行咨询
        【知识库内容】
        {content}
        【用户提问】
        {user_question}
    """
)
#定义管道
chain = rag_prompt | llm_ai

if __name__ == '__main__':
    user_question = "订单怎么还没发货，怎么修改售后地址"
    #先去向量数据库 检索返回合适的几段内容
    search_doc = retriever.invoke(user_question)
    print("检索后的文档列表为{}".format(search_doc))
    for index, doc in enumerate(search_doc, start=1):
        print("检索片段{}:{}".format(index,doc.page_content))
        print("检索的元数据为{}".format(doc.metadata))

    print("=====================")
    #取出已保存的原文拼接，
    rag_content = "\n\n".join([doc.page_content for doc in search_doc])
    print("检索的大模型参考资料为{}".format(rag_content))
    #将拼接好的检索数据交给大模型
    response = chain.invoke({
        "content":rag_content,
        "user_question":user_question
    })
    print("客服回复{}".format(response.content))