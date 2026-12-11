"""
需求“：整合之前的知识点：单轮大模型对话接口
1.基于FastAPI开发单轮对话接口，封装大模型调用，兼容openai协议
2.定义pydantic请求体：prompt提示词、model模型名称、温度参数
3.定义响应体：樊麾大模型回答，接口耗时、输入token、输出token
4.在前端演示
5.增加异常捕获、超时处理
"""


from fastapi import FastAPI, HTTPException
from pydantic import BaseModel,Field
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
import time
import os
from dotenv import load_dotenv

load_dotenv(verbose=True)

#2.请求模型定义：
class LLMChatRequest(BaseModel):
    prompt:str =Field(description="用户提示词，单轮提问内容")
    model:str=Field(default="deepseek-flash",description="模型名称")
    temperature:float=Field(default=0.7,ge=0.0,le=1.0,description="温度参数，0~1之间")

#响应模型定义
class LLMChatResponse(BaseModel):
    answer:str
    model:str
    temperature:float
    input_tokens:int
    output_tokens:int
    cost_time:float =Field(description="耗时，单位秒")


app = FastAPI(title="单轮大模型对话接口(langchain版本)", version="1.0.0")

#定义核心对话接口
@app.post("/api/llm/single_chat",response_model=LLMChatResponse,summary="单轮大模型对话")
async def single_chat(req:LLMChatRequest):
    start_time = time.time()

    try:
        llm = init_chat_model(model=req.model, api_key=os.getenv("DEEPSEEK_API_KEY"),
                              base_url=os.getenv("DEEPSEEK_BASE_URL"), temperature=req.temperature)

        msg = HumanMessage(content=req.prompt)

        resp = await llm.ainvoke([msg])

        # 从返回结果里面提取大模型输出文本内容
        answer_text = resp.content
        usage = resp.usage_metadata

        prompt_tokens = usage["input_tokens"]
        completion_tokens = usage["output_tokens"]

        cost = round(time.time() - start_time, 2)

        return LLMChatResponse(
            answer=answer_text,
            model=req.model,
            temperature=req.temperature,
            input_tokens=prompt_tokens,
            output_tokens=completion_tokens,
            cost_time=cost
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"大模型调用失败：{str(e)}")


#定义根路由 测试服务是否启动
@app.get("/")
async  def index():
    return {"msg":"单轮大模型接口已经启动，请访问 /docs 调试！！！！"}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
