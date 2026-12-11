#pip install langchain-huggingface
#pip install sentence-transformers

import os

from langchain_huggingface import HuggingFaceEmbeddings


#实例化嵌入模型对象
embed_model = HuggingFaceEmbeddings(model_name=os.path.expanduser("../model/bge-base-zh-v1.5"))


query="你好，世界"

#调用embed_query方法 专门针对单个字符串做向量化 输入一段文本 输出一维向量列表
print(embed_model.embed_query(query))


#定义多条文档组成的列表 准备批量文档向量化
data_list=["你好，世界","你好，世界"]

print(embed_model.embed_documents(data_list))