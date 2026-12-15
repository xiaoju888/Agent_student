#JSONLoader：json就是键值对的结构化数据，数组、对象都可以卸载里面 。json lines 它的文件里面每一行就是一个独立的json对象
#jsonloader和普通的加载器不一样，像txt、csv 直接丢文件路径就行 但是json是一个嵌套结构，里面字段很多，机器不知道json里面那一部分是想要作为知识库的内容，所以就要用到jq_schema 也叫jq表达式
#jq是什么？
#理解成专门处理json字段的筛选语法，写一句jq表达式，告诉加载器，去json文件里面把那个字段拿出来，当做document的page_content正文内容，剩下的字段 还可以放到metadata元数据里面保存
#如果读取的是json文件，每一行一条json。代码里面要加上json_line=true
from langchain_community.document_loaders import JSONLoader

file_path="./data.json"

#定义jq表达式 从json结构中读取我们需要的文本
#.[]代表遍历顶层数组里面的每一个元素  .text 取出每个元素内部的text字段的值
jq_expr=".[].text"

loader = JSONLoader(file_path=file_path, jq_schema=jq_expr, json_lines=False)

docs = loader.load()

print(f"总共加载到：{len(docs)} 个document对象")

for index,doc in enumerate(docs):
    print("-----------------------------------")
    print(f"第：{index+1} 个文档page_content")
    print(doc.page_content)
    print("元数据信息：",doc.metadata)