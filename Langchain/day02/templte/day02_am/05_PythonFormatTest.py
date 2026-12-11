#1.简单直接替换
greeting="hello，{}".format("zhangsan")
print(greeting)

#2.位置参数 大括号写数字
info="Name：{0}，age：{1}".format("zhangsan",20)
print(info)

#3.关键字参数：
infos="Name：{name}，age：{age}".format(name="zhangsan",age=20)
print(infos)

#4.字典解包 这是langchain最贴近的写法
person={"name":"zhangsan","age":49}

#用**解包
infoss="Name:{name},age:{age}".format(**person)
print(infoss)

print("=======模拟大模型提示词====================")
prompt_template="""
请扮演：{role} 用{style}好语气回答用户的问题
用户提问：什么是大模型
"""

#准备参数字典 存放占位符对应的真实内容
msg={
    "role":"大学计算机老师",
    "style":"通俗易懂"
}

#调用字符串的format方法啊完成模板内容的填充
final_prompt = prompt_template.format(**msg)

print("================= 填充完成，送给大模型的完整提示词============")
print(final_prompt)