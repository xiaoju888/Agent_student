#1.使用构造方法 实例化提示触摸板

from langchain_core.prompts import  PromptTemplate

#调用提示词的构造方法，实例化提示词的模版对象
template = PromptTemplate(template="请评价{product}的优缺点，包括{aspect1}和{aspect2}，",
                          input_variables=["product", "aspect1", "aspect2"])

#调用模版对象format方法 传入各个占位符对应的真实参数
prompt_1 = template.format(product="智能手机", aspect1="电池续航", aspect2="拍照质量")
prompt_2 = template.format(product="笔记本电脑", aspect1="处理速度", aspect2="便携性")
print(prompt_1)
print(prompt_2)

print("================ 使用from_temple 方法 实例化提示词模版")

temple = PromptTemplate.from_template("请给我一个 关于{topic}的{type}的解释")

#创建模版对象的format方法 传入占位符对应的真实内容
prompt = temple.format(type="详细", topic="量子力学")
print(prompt)
print("======================== 部分提示模板========")
print("=======1.实例化故过程中 指定不可变参数")
template2 = PromptTemplate(template="{foo}，{bar}", input_variables=["foo", "bar"],
                                 partial_variables={"foo": "hello"})

prompt2 = template2.format(bar="world")

print(prompt2)

print("==========2.使用parital方法 指定默认值")

template3 = PromptTemplate.from_template("{foo},{bar}")

partial_template = template3.partial(foo="hello")

prompt3 = partial_template.format(bar="zhangsan")
print(prompt3)

print("============调用方式：==============")
print("==============1.invoke方法调用")

template4 = PromptTemplate.from_template("{username} {age}")
#调用invoke
prompt4 = template4.invoke({"username": "zhangsan", "age": "18"})
print(prompt4,type(prompt4))

#调用tostring方法 把对象转换成字符串
prompt_str = prompt4.to_string()
print(prompt_str,type(prompt_str))