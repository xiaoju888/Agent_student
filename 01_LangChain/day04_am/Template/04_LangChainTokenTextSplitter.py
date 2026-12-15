#tokentextsplitter：是按照大模型token数量来切割文本的切分器，他会用模型对应的分词器把文本转成token，控制每一块的token上限
#并且a尽量在句子结尾这种自然边界切开，保护语义完整

#为什么要按照token分隔，而不是字符分隔？
#1.大模型的输入上限，限制的就是token数量
#2.大模型计费，就是按照token收费

#注意：
#它的分块逻辑没核心依据两个 ：token数量+自然边界
#优点：
#1.和大模型原生的token逻辑完全一致，token数量精准可控，同时尽量保持语义完整
#缺点：
#底层依赖对应的token编码器分七次，对中文、专业领域文本，分词效果有时候不理想

from langchain_text_splitters import TokenTextSplitter

text_splitter = TokenTextSplitter(chunk_size=33, chunk_overlap=0, encoding_name="cl100k_base")

#定义带分隔的原始长文本字符串
text=("人工智能是一个强大的开发框架。它很支持多种语言和模型供应链。人工智能是指通过计算机程序模拟人类智能的一门科学。自20世纪50年代诞生以来，人工智能经历了多次的起伏")

texts = text_splitter.split_text(text)

print(f"原始文本被分割了：{len(texts)} 个块")

for index,chunk in enumerate(texts):
    print(f"块：{index+1}  长度：{len(chunk)}  内容：{chunk}")