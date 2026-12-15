from dns.dnssecalgs.eddsa import PrivateEDDSA
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from  langchain_text_splitters import RecursiveCharacterTextSplitter

from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader

# 获取当前脚本所在目录
base_dir = Path(__file__).resolve().parent

# 返回上一级目录并定位PDF
pdf_path = base_dir.parent / "我最爱的人.pdf"

loader = PyPDFLoader(str(pdf_path))
documents = loader.load()

print(f"原始加载得到的文档数量：{len(documents)}")
print(f"原始文档总字符长度：{len(documents[0].page_content)}")

print("="*100)

text_splitter = RecursiveCharacterTextSplitter(chunk_size=100, chunk_overlap=30, separators=["\n\n", "\n", "。", "，", " "])

#执行文档切分 split_documents 传入document对象列表 会自动保留metadata元数据
split_docs = text_splitter.split_documents(documents)

print(f"切分之后，生成的chunk小块数量：{len(split_docs)}")

for index,doc in enumerate(split_docs):
    print(f"第：{index+1}个chunk 字符长度：{len(doc.page_content)})")
    print(doc.page_content)
    print("元数据metadata：",doc.metadata)