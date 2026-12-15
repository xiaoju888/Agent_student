"""轻量哈希嵌入  默认用于 milvus lite 本地知识库"""

import hashlib
import math
import re
from typing import Iterable
from .config import HASH_DIM

#1.编译合格匹配规则；匹配两类内容：
_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[一-鿿]")

#2.定义轻量哈希嵌入类
class HashingEmbeddings:
    #1.初始化嵌入向量维度，默认读取配置文件中的配置
    def __init__(self,dim:int=HASH_DIM):
        #校验温度，向量维度不能小于等于0 非法维度直接抛出异常
        if dim<=0:
            raise ValueError("dim 必须大于 0")
        self.dim = dim
    def _tokens(self,text:str)->list[str]:
        #1.正则匹配提取所有片段 全部转换为小写
        raw = _TOKEN_RE.findall((text or "").lower())
        #2.定义 最终存放token的列表
        tokens:list[str] = []
        #3.定义缓存 列表 用来连接收集一串中文单子，
        chinese_run:list[str] = []

        #内部配套flush函数 把缓存里攒好的一串中文 生成 bigram 二元token
        def flush()->None:
            #判断缓存里只有1个中文单子的情况  没法组成二元组 直接把单个字作为token
            if len(chinese_run)==1:
                tokens.append(chinese_run[0])
            else:
                #循环生成向量两个字的二元组合 比如说【智，能，问，数】 智能 能问 问数
                for index in range(len(chinese_run)-1):
                    tokens.append(chinese_run[index]+chinese_run[index+1])
                tokens.append("".join(chinese_run))
        #遍历正则取出来的每一个原始的片段
        for token in raw:
            if len(token)==1 and "一" <=token <="鿿":
                chinese_run.append(token)
            else:
                flush()
                tokens.append(token)
        flush()
        return tokens

    #定义方法 输入单条文本 输出一条浮点向量
    def _embed(self,text:str)->list[float]:
        vector=[0.0]*self.dim
        for token in self._tokens(text):
            digest = hashlib.md5(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]
        return vector
    #批量文档嵌入方法：接收一批文本，批量生成向量 对应langchain标准接口
    def embed_documents(self,texts:Iterable[str])->list[list[float]]:
        return [self._embed(text) for text in texts]
    #查询嵌入方法，单条查问文本生成向量
    def embed_query(self,text:str)->list[float]:
        return self._embed(text)