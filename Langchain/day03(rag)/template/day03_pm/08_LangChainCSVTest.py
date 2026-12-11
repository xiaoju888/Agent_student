#CSV文件
#CSVLoader 专门用来加载csv表格文件
#和txt加载器不一样，textloader是把整个文件全部当成一大段文本，生成一个document对象。但是csvloader 他是按照行进行处理表格，csv里面的每一行表格 都会生成独立的document文档
#坑：CSVloader默认会把第一行当成表头，如果你的第一行不是表头，是真实的数据 加载出来的内容 就会出错 这个一定要留意

from langchain_community.document_loaders import CSVLoader

loader = CSVLoader(file_path="./student.csv", encoding="utf-8")

docs = loader.load()

print(f"一共加载出来：{len(docs)} 个document对象！！！！")

for inx, doc in enumerate(docs):
    print("=================================")
    print(f"第{inx+1}个文档内容")
    print(doc.page_content)
    print(f"元数据metadata：{doc.metadata}")