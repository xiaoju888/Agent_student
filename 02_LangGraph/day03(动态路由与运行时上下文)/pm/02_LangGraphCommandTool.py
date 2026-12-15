"""
传统方式：
节点：customer_lookup_tool
调用customer_lookup_info工具 获取客户信息
return 返回结果

方式2：工具内部直接返回command：
工具函数：customer_lookup_info内部：
    根据客户ID查询数据库
    :return command。......

"""
import time
import random
import sqlite3
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
from langgraph.types import Command

#1.定义流程图全局状态
class SupportSate(TypedDict):
    customer_id:str
    customer_info:dict
    messages:Annotated[list,lambda x,y: x+y]
    issue_resolved:bool

#2.数据库初始化函数  #我就不采用mysql  你呢 需要改成mysql 晚上发给我
def init_db():
    con = sqlite3.connect("customer.db")
    cur = con.cursor()
    #编写建表sql语句：
    create_sql="""
    CREATE TABLE IF NOT EXISTS customer (
        customer_id TEXT PRIMARY KEY,
        name TEXT,
        email TEXT,
        membership_level TEXT,
        account_status TEXT
    )
    """
    cur.execute(create_sql)
    #定义测试客户数据 多条删记录放在列表中
    test_data = [
        ("CUST001", "张三", "zhangsan@163.com", "金牌会员", "正常"),
        ("CUST002", "李四", "lisi@qq.com", "银牌会员", "正常"),
        ("CUST003", "王五", "wangwu@gmail.com", "普通会员", "正常"),
        ("CUST004", "赵六", "zhaoliu@126.com", "金牌会员", "冻结"),
        ("CUST005", "孙七", "sunqi@outlook.com", "银牌会员", "正常"),
        ("CUST006", "周八", "zhouba@sina.com", "普通会员", "注销"),
        ("CUST007", "吴九", "wujiu@163.com", "金牌会员", "正常"),
        ("CUST008", "郑十", "zhengshi@qq.com", "银牌会员", "异常"),
        ("CUST009", "陈十一", "chen11@gmail.com", "普通会员", "正常"),
        ("CUST010", "林十二", "lin12@126.com", "金牌会员", "正常")
    ]
    #编写插入SQL
    #INSERT OR IGNORE 如果主键冲突 数据已经存在 就直接忽略
    insert_sql="""
    INSERT OR IGNORE INTO customer
    (customer_id,name,email,membership_level,account_status) VALUES(?,?,?,?,?)
    """
    #批量执行插入 一次性把多条测试数据写入数据库
    cur.executemany(insert_sql,test_data)
    #提交事务
    con.commit()
    #关闭数据库连接
    con.close()

#2.数据库查询工具函数
def lookup_customer_info(customer_id:str) -> dict:
    """查询客户信息 ，从sqllite数据库读取，替代原来的内存字典
    :param customer_id:需要查询的客户编号
    return：返回客户信息字典，查询不到则返回携带error的标识字典
    """
    print(f"===正在查询客户ID：{customer_id} 的信息！！！！")
    time.sleep(1)

    try:
        # 建立和数据库的连接
        con = sqlite3.connect("customer.db")
        # 设置查询结果支持通过列明获取数据，不再只能通过下标
        con.row_factory = sqlite3.Row
        # 创建游标对象 准备执行查询sql
        cur = con.cursor()
        # 查询sql语句
        sql = "select customer_id,name,email,membership_level,account_status from customer where customer_id=?"
        # 执行sql
        cur.execute(sql, (customer_id,))
        # 获取查询结果的第一条记录 如果没有数据 返回none
        row = cur.fetchone()

        con.close()

        # 判断是否查询到客户数据
        if row:
            # 将对象转换成python字典，方便上层代码使用
            customer_info = dict(row)
            print(f"找到客户信息：{customer_info}")
        else:
            print(f"没有找到客户ID：{customer_id} 的信息！！1")
            customer_info = {"error": "客户信息未找到！！！"}
    except Exception as e:
        print(f"数据库查询异常：{str(e)}")
        customer_info = {"error": "数据库访问失败！！！"}
    return customer_info

#定义客户信息查询工具节点：
def customer_lookup_tool(state:str) -> Command[SupportSate]:

    print("======执行节点：customer_lookup_tool====")
    customer_id = state["customer_id"]
    #调用之前封装好的数据库查询函数，传入客户编号
    customer_info = lookup_customer_info(customer_id)
    #返回command指令对象
    return Command(
        update={
            "customer_info":customer_info,
        "messages":[("system",f"已查询客户：{customer_id} 的信息1！！")]},
        goto="support_agent"
    )

#定义客服代理节点：
def support_agent(state:SupportSate) -> Command[SupportSate]:
    print("===执行节点：support_agent====")
    customer_info = state["customer_info"]
    messages = state["messages"]

    #判断客户信息字典中是否存在error键
    if "error" in customer_info:
        response="抱歉，我们无法找到您的客户信息，请您确认提供的客户ID是否正确！！！"
        next_node=END
    else:
        membership_level = customer_info.get("membership_level", "未知")
        name = customer_info.get("name", "客户")

        #判断会员等级
        if membership_level=="金牌会员":
            response=f"尊敬的金牌会员：{name}，您好，我们非常重视您的额问题，将优先为您处理！！！"
        elif membership_level=="银牌会员":
            response = f"尊敬的银牌会员：{name}，您好，我们非常重视您的额问题，将优先为您处理！！！"
        elif membership_level=="铜牌会员":
            response = f"{name}，您好，我们会尽快给您解决问题！！！"
        else:
            response = f"尊敬的银牌会员：{name}，您好，感谢您的咨询"

        response+="\n\n我们已经收到您的问题，正在为您处理...."
        next_node="issue_resolved"
    return Command(
        update={
            "messages":[("assistant",response)]
        },
        goto=next_node
    )

#问题解决器：
def issue_resolved(state:SupportSate) -> Command[SupportSate]:
    print("====执行节点：issue_resolved====")
    print("正在分析和解决客户问题。....")
    time.sleep(1)
    resolved = random.choice([True, False])
    if resolved:
        response="您的问题已成功解决，如果给还有其他需要帮助的地方，请随时告诉我们！！！"
        issue_status=True
    else:
        response="我们正在进一步处理您的问题，稍后会有专员与您联系..."
        issue_status=False
    return Command(
        update={
            "messages":[("system",response)],
            "issue_status":issue_status
        },
        goto=END
    )

def main():
    print("=========command工具内部状态更新演示===数据库版本-------")
    init_db()

    builder = StateGraph(SupportSate)

    builder.add_node("customer_lookup_tool",customer_lookup_tool)
    builder.add_node("support_agent",support_agent)
    builder.add_node("issue_resolved",issue_resolved)
    builder.add_edge(START,"customer_lookup_tool")

    graph = builder.compile()

    #测试：金牌会员
    print("测试1：金牌会员客户：")
    initial_state={
        "customer_id":"CUST001",
        "customer_info":{},
        "messages":[("user","我需要查询我的账户信息")],
        "issue_status":False
    }

    print(f"初始状态：{initial_state}")
    result = graph.invoke(initial_state)
    print("最终状态：",result)
    print("="*150)
    print("测试2：不存在的客户：")
    initial_state = {
        "customer_id": "CUST999",
        "customer_info": {},
        "messages": [("user", "我需要查询我的账户信息")],
        "issue_status": False
    }

    print(f"初始状态：{initial_state}")
    result = graph.invoke(initial_state)
    print("最终状态：", result)
    print("=" * 150)

    print("测试1：普通会员用户：")
    initial_state = {
        "customer_id": "CUST009",
        "customer_info": {},
        "messages": [("user", "我需要查询我的账户信息")],
        "issue_status": False
    }

    print(f"初始状态：{initial_state}")
    result = graph.invoke(initial_state)
    print("最终状态：", result)
    print("=" * 150)

if __name__ == '__main__':
    main()