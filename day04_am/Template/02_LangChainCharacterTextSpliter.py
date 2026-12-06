#characterTextSplitter 按照字符切分
#是按照我们指定的分隔符把文本切开，同时控制每一块最大的字符长度，还支持块与块设置重叠文本的基础文档切分器
#1.chunk_size：它允许每一块最多允许多少个字符，默认是4000
#2.chunk_overlap：相邻两个块之间，保留多少个字符为重叠内容，默认200
#3.separator：分隔符，默认是\n\n 也就是两个换行 对应文档里空一行
#逻辑：优先用这个分隔符切分文本，切出来的片段 如果长度小于chunk_size 就直接作为一个块，如果切完还是超长，他会继续硬切
#4.length_function：用来计算文本长度用的函数，默认是python的len 直接统计字符个数

#缺点：
#他会按照你给的一个分隔符切割，如果用\n\n切，但是文档里面没有空行，那它就只能粗暴按照字符硬切 很容易切断一句话，破坏语义 所以它属于比较基础的切分器

from langchain_text_splitters import CharacterTextSplitter
text="""大模型知识库RAG，全称检索增强生成。 它的核心思路是把私有文档加载、切分、向量化存入向量数据库。

当用户提问的时候，先根据问题检索相关的文本内容，把片段连同问题一起交给大模型。
让大模型给参考我们自己的资料来回答，而不是依靠训练模型训练时学到的知识
"""

text_splitter = CharacterTextSplitter(separator="\n\n", chunk_size=100, chunk_overlap=20, length_function=len)


#通过split方法 传入原始差个文本：执行切分
chunks = text_splitter.split_text(text)
print(f"一共输出：{len(chunks)} 个块")
for index,chunk in enumerate(chunks):
    print(f"第：{index+1} 块===================")
    print(chunk)
