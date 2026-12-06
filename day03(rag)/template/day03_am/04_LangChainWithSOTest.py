from typing import Optional, List

print("==========1.多条相似实体被合并/串值===================")
from pydantic import BaseModel,Field
from langchain.chat_models import init_chat_model
import os
from dotenv import load_dotenv
load_dotenv(override=True)

#定义实体
class OrderInfo(BaseModel):
    order_name: str= Field(description="订单名称")
    money: float = Field(description="金额")
    create_time: str = Field(description="创建时间")


llm = init_chat_model(
    model="deepseek-flash",
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com/v1",
    extra_body={
        "thinking": {
            "type": "disabled"
        }
    }
)

# structured_llm = llm.with_structured_output(OrderInfo)
#
# text="""
# 订单A：水果礼盒，金额 129,2026-11-01
# 订单B：水果礼盒，金额 256,2026-11-03
# """
#
# res = structured_llm.invoke(text)
#
# print(res)
#
# print("==========================2.字段语义相似，值被添反")
# class PayInfo(BaseModel):
#     order_total: float=Field(description="订单金额")
#     real_pay:float = Field(description="支付金额")
#
#
# structured_pay = llm.with_structured_output(PayInfo)
# text="订单总额360元，优惠60元，实际付款300元"
# res2 = structured_pay.invoke(text)
# print(res2)

#优化后完整代码：
#优化的地方：
"""
1.实体外层套list[] 支持多条相似数据 避免模型丢弃合并
2.全部字段改为Optional[类型] =None
3.File描述增加约束
4.增加歧义标记字段
5.外部增加业务校验层
6.prompt追加约束
"""

class OrderItem(BaseModel):
    order_name: Optional[str]=Field(
        default=None,
        description="订单名称，原文不存在就返回null，禁止瞎编，不要复用其他订单信息"
    )
    money: Optional[float] = Field(
        default=None,
        description="订单金额，原文不存在就返回null，禁止瞎编，不要与其他订单信息串值"
    )
    create_time: Optional[str] = Field(
        default=None,
        description="创建日期，原文不存在就返回null，禁止自己生成日期"
    )
    is_ambiguouts: bool = Field(
        default=None,
        description="是否存在歧义无法区分。true标记歧义，false信息正常"
    )
    admbiguous_data :Optional[str]=Field(
        default=None,
        description="歧义说明，无歧义填null"
    )

class OrderResult(BaseModel):
    orders: List[OrderInfo]=Field(
        description="提取酥油订单，一条订单对应数组一个对象，严禁合并相似订单、丢记录"
    )


structured_result = llm.with_structured_output(OrderResult)
#业务校验函数：模型做不了语义/业务校验
def business_validate(order_list:List[OrderItem])->List[OrderItem]:
    for order in order_list:
        #金额 不能为空或者小于0 
        if order.money is not None and order.money <0:
            order.is_ambiguouts=True
            order.admbiguous_data="金额为负数，不符合业务规则！！！"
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

result.orders = business_validate(result.orders)
for item in result.orders:
    print(item.model_dump())