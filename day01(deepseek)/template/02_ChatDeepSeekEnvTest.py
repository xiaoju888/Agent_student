#1.导入包
from langchain_deepseek import ChatDeepSeek
#2.daoru os模块 作用 读取操作系统的环境变量
import os
#3.从python-dotenv库导入 函数 load_dotenv就是可以读取项目目录下的.env文件 把文件里面的键值对 添加环境变量中
from dotenv import load_dotenv

#4.执行load方法 加载配置文件 verbose=True 覆盖已经存在的同名环境变量
load_dotenv(verbose=True)

#5.从环境变量中读取API的值 保存到变量中
#os.getenv好处：如果这个环境变量不存在 不会直接崩溃 返回none
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL")

#6.准备创建模型客户端
deepseek_llm = ChatDeepSeek(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL, model="deepseek-flash")
print(deepseek_llm.invoke("讲个笑话"))
"""
content = 'AI的回答”'
additional_kwargs = {这是deepseek-falsh的思考过程
  'refusal': None,
  }
  'reasoning_content':模型内部的推理链
response_metadata = { 本次API调用的原数据 记录本次请求的各类统计信息
  'token_usage': {
    'completion_tokens': 213,模型一共输出213个token
    'prompt_tokens': 33,我们发给模型的提问 消耗33个输入token
    'total_tokens': 246, 本次请求总token的数量 
    'completion_tokens_details': {
      'accepted_prediction_tokens': None,
      'audio_tokens': None,
      'reasoning_tokens': 99,
      'rejected_prediction_tokens': None
    },
    'prompt_tokens_details': {
      'audio_tokens': None,
      'cached_tokens': 0
    },
    'prompt_cache_hit_tokens': 0,
    'prompt_cache_miss_tokens': 33
  },
  'model_provider': 'deepseek',
  'model_name': 'deepseek-flash',
  'system_fingerprint': 'bc19ba97cbe016479903222bb1578db6',
  'id': '914a4ae4-0dce-4f21-8c21-e7b933810f7c',
  'finish_reason': 'stop',
  'logprobs': None
}
id = 'lc_run--01a1d3a3-6151-7488-ab16-5b8c32cde50c-0'
tool_calls = [] invalid_tool_calls = [] usage_metadata = {
  'input_tokens': 33,
  'output_tokens': 213,
  'total_tokens': 246,
  'input_token_details': {
    'cache_read': 0
  },
  'output_token_details': {
    'reasoning': 99
  }
}
"""

