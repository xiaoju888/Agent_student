#txt文件就是我们平时记事本保存的纯文本文件，里面有文字、没有复杂格式、是最简单的一种文档  textloader
#textloader 专门用于处理txt后缀文件的加载器。
#注意：字符集问题

from langchain_community.document_loaders import TextLoader
#1.实例化加载器被对象 创建textloader实例
loader = TextLoader(file_path="./test.txt", encoding="utf-8")

#2.调用load方法 执行磁盘文件读取操作
documents = loader.lazy_load()

doc = documents[0]
print(doc)
print("========================")
print(doc.page_content)
print("========================")
print(doc.metadata)