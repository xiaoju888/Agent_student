# 1.简单直接替换
greeting = "hello{}".format("world")
print(greeting)
# 2、位置参数
data2 = "my name is{0}, 年龄:{1},性别{2}".format("ju","22","nan")
print(data2)

#4.字典解包
person = {
    "name":"zhangsna",
    "age":"22",
    "sex":"男"
}
data3 = "Name{name},age{age},sex{sex}".format(**person)
print(data3)

print("===========模拟大模型提示词======")
prompt_template = """
请扮演"{role},用{style}好语气回答用户的问题
用户提问:你是什么大模型
"""

#假设用户传参，
msg = {
    "role":"大学计算机老师",
    "style":"通俗易懂"
}
#调用字符串的format完成提示词占位符的填充
final_prompt = prompt_template.format(**msg)
print(final_prompt)