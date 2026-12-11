from typing import Optional,List
from langchain.chat_models import init_chat_model
import os 
from dotenv import load_dotenv
from pydantic import BaseModel, Field



load_dotenv()

# 1.初始化大模型
llm_ai = init_chat_model(
    model = "deepseek-flash",
    api_key = os.getenv("DEEPSEEK_API_KEY"),
    base_url = os.getenv("DEEPSEEK_BASE_URL"),
    timeout = 30,
    max_retries = 2,
    extra_body = {"thinking":{
        "type":"disabled"
    }}
)




"""
1. 实体外层套List[] 支持多条相似的数据 避免模型丢弃合并
2. 全部字段改为Options[类型] = None
3. Field 增加description 进行描述
4. 增加歧义字段的标记
5. 外部额外增加业务校验
6. prompt增加约束
"""

#定义其数据结构
class OrderInfo(BaseModel):
    order_name : str = Field(decription="订单名称")
    create_time : str = Field(description="创建时间")
    money : float = Field(description="订单金额")



class OrderItem(BaseModel):
    order_name : Optional[str] = Field(
        default = None,
        description = "订单编号，原文不存在就返回null，禁止生成原文不存在的内容"
    )
    money : Optional[float] = Field(
        default = None,
        description = "订单金额，原文不存在就返回null, 禁止生成原文不存在的内容"
    )
    create_time : Optional[str] = Field(
        default=None,
        description = "订单创建时间，原文不存在就返回null，禁止生成原文不存在内容"
    )
    is_ambiguouts : bool = Field(
        default = None,
        description="是否有歧义，true标记为有歧义，false标记为无"   
    )
    remark : Optional[str] = Field(
        default = None,
        description = "歧义备注、说明，无歧义就填null"
    )

class OrderResult(BaseModel):
    orders : List[OrderInfo] = Field(
        description="提取酥油订单，一条订单对应数组一个对象，严禁合并相似订单、丢记录"
    )

structured_result = llm_ai.with_structured_output(OrderResult)

#做业务上的校验函数：模型做不了语义/业务校验
def bushiness_validate(order_list: List[OrderItem]) -> List[OrderItem]:
    for order in order_list:
        #金额不能为空 或者 不能小于0
        if order.money is None or order.money<0:
            order.is_ambiguouts = True
            order.remark = "金额不能为空或者小于0，不符合业务规则"  
        return order_list

# 定义提示词
prompt="""
只提取文本里面明确给出的信息！
规则：
1.原文没有的字段，统一返回null，严禁编造、推测、脑补任何内容
2.多条相似订单分开提取、不能合并、不能互相串字段
3.信息分不清、存在歧义时，打开is_ambiguouts标记并填写原因，不要瞎填数据

下面是待提取的文本：
订单A：水果礼盒，金额 129,2026-11-01
订单B：水果礼盒，金额 256,2026-11-03
"""

#调用结构化输出
result = structured_result.invoke(prompt)

result.orders = bushiness_validate(result.orders)
for item in result.orders:
    print(item.model_dump())