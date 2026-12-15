# #webbaseloader网页加载器
# #加载markdown
# #word 老版本后缀.doc 二进制就格式兼容性比较差 尽可能选择 新版本：.docx
# #pyPDFLoader专门用于读取PDF文件
#
# #注意：网页加载、依赖网络、网络慢、网页反扒 会加载失败
# #word、pdf 如果有里面有大量的图片扫描件，不是文件，普通加载器是读取不出图片的文字，需要ocr识别的加载器
# #就得doc格式兼容性很差 优先使用docx
#
# import os
# from langchain_community.document_loaders import (
#     WebBaseLoader,
#     Docx2txtLoader,
#     PyPDFLoader, UnstructuredMarkdownLoader, TextLoader
# )
#
# #1.设置环境变量 消除控制台 警告
# os.environ["USER_AGENT"]="Mozilla/5.0 (Windows NT 6.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
#
# #2.加载网页html
# web_url="https://www.langchain.com"
#
# web_loader = WebBaseLoader(web_url)
#
# web_loader.session.headers.update({
#     "User-Agent":"Mozilla/5.0 (Windows NT 6.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
# })
#
# web_docs = web_loader.load()
# print(f"网页加载到的文档数量：{len(web_docs)}")
# print("网页提取部分内容：")
# print(web_docs[0].page_content[:300])
#
#
# print("================加载本地PDF文件================")
# pdf_path="./我最爱的人.pdf"
# #PDF的规则：一页PDF生成一个document对象 一页对应一个文档对象  它没有encoding编码参数 传的话 直接报错
# pdf_loader = PyPDFLoader(pdf_path)
# #读取pdf磁盘文件
# pdf_docs = pdf_loader.load()
#
# print(f"PDF一共多少页，对应多少个document：{len(pdf_docs)}")
# print("PDF第一页的内容：")
# print(pdf_docs[0].page_content[:300])
# print("PDF元数据：记录页码：",pdf_docs[0].metadata)
#
#
# print("===================加载word文档=================")
# docx_loader = Docx2txtLoader("./我最爱的人.docx")
# docx_docs = docx_loader.load()
#
# print(f"docx文档加载数量：{len(docx_docs)}")
# print(docx_docs[0].metadata)
# print(docx_docs)
#
#
# print("================读取md文件=================")
# #方式1：UnstructuredMarkdownloader  这种它的缺点：依赖包很多，windows环境容易卡死、无输出
# #能力：可以识别md标题、列表、表格，把不同md元素超分成多个document对象
# # md_loader = UnstructuredMarkdownLoader(r"./langchain笔记.md")
# # md_docx = md_loader.load()
# #
# # print(md_docx)
#
# #方式2：textloader
# #textloader专门读取纯文本文件，.md本身就是纯文本格式 直接读取
# md_loader = TextLoader(r"./langchain笔记.md", encoding="utf-8")
# md_docs = md_loader.load()
#
# print(md_docs)
# print(md_docs[0].metadata)
# print(md_docs[0].page_content)
#
#
# print("======================加载文件夹====================")
# #directoryLoader 一次性读取整个文件夹里面所有的文档
# #langchain加载文件夹，就是使用directoryloader文件夹加载器，扫描指定的文件路径，自动读取里面符合条件的全部内容，批量转换成langchain标准的文档对象，不用逐个文件编写加载代码

from pathlib import Path
from langchain_community.document_loaders import DirectoryLoader
from langchain_community.document_loaders import PythonLoader
from pprint import pprint

dr = DirectoryLoader(
    path=str(Path(__file__).resolve().parents[3] / "day03(RAG文档加载与LCEL)" / "pm" / "template"),
    # 通配符 只匹配后缀是.py的文件 也就是读取python源码文件
    glob="*.py",
    use_multithreading=True,
    show_progress=True,
    loader_cls=PythonLoader
)

docs = dr.load()

print(len(docs))
for doc in docs:
    pprint(doc)
