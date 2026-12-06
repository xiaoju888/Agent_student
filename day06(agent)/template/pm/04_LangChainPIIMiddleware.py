import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import PIIMiddleware
from langchain.agents.middleware.pii import PIIMatch
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
#内存版的检查点存储， 也就是会话存储器 作用：同一个thread_id下多次invoke调用可以共享 累计历史对话



#使用tool装饰器 定义工具 查询订单
@tool
def query_order(order_id:str)->str:
    """根据订单号查询订单信息"""
    return f"订单：{order_id} 状态：已发货"

load_dotenv()

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#自定义类 17694810705  176****0705
class MaskPIIMiddleware(PIIMiddleware):
    """脱敏格式自定义版，复用父类的检测逻辑和生效位置 只改替换什么"""
    def _process_content(self,content:str)->tuple[str,list[PIIMatch]]:
        matches = self.detector(content)
        #如果没有匹配到任何敏感信息 直接返回原文
        if not matches:
            return content,[]
        result=content
        #从后往前排序 再替换
        for m in sorted(matches,key=lambda x: x["start"],reverse=True):
            value = m["value"]
            #判断当前敏感类型是不是邮箱
            if self.pii_type=="email":
                #找@的位置 @前面全部替换成* 保留域名部分
                masked = "*" + value[value.index("@"):]
            elif self.pii_type=="phone":
                masked = value[:3] + "****" + value[-4:]
            else:
                masked = "****"
            result = result[:m["start"]] + masked + result[m["end"]:]
        return result,matches
#中间间1：邮箱脱敏中间件实例
email_pii = MaskPIIMiddleware("email", detector=r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                                   apply_to_input=True, apply_to_output=False)

# 中间件2电话号的脱敏
phone_pii = MaskPIIMiddleware("phone", detector=r"1[3-9]\d{9}", apply_to_input=True, apply_to_output=False)

agent = create_agent(model=llm, tools=[query_order], middleware=[email_pii, phone_pii])



if __name__ == '__main__':
    user_input="帮我查询订单A1002，我的联系电话是：13812345678，邮箱：zhangsan@163.com"
    print("用户原始输入：",user_input)
    res = agent.invoke({"messages": [{"role": "user", "content": user_input}]})

    print("中间件脱敏之后 模型看到的内容：")
    print(res["messages"][0].content)
    print("agent最终回答：",res["messages"][-1].content)