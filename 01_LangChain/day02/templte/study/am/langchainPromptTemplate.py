from langchain_core.prompts import PromptTemplate

#调用提示词的构建方法，实例化提示词的末班对象
template = PromptTemplate(
    template = "请评价{product},包括{aspect1}和{aspect2}",
    input_variables = ["product","aspect1","aspect2"]
)
#调用模板对象的format方法，传入各个占位符的真实参数
prompt1 = template.format(product = "台式电脑",aspect1="性能好",aspect2="造价贵")
prompt2 = template.format(product="笔记本电脑",aspect1="便携度高",aspect2="美观小巧")
print(prompt1)
print(prompt2)

print("=============使用期form_temple方法 实例化提示词模板")

template2 =  PromptTemplate.from_template(
    "请给我一个关于{topic}的{type}的解释"
)
response2 = template2.format(topic="高等数学",type="详细简单")
print(response2)

print("===========1.实例化过程中 指定不可变参数")
template2 = PromptTemplate(
    template = "{foo},{bar}",
    input_variables = ["foo","bar"],
    partial_variables = {"foo":"hello"}
)
prompt2_response = template2.format(bar="world")
print(prompt2_response)

