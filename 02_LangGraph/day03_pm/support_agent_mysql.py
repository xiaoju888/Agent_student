import time          # 用 time.sleep 模拟耗时操作
import random        # 用 random.choice 随机模拟“问题是否解决”
import pymysql       # 用 PyMySQL 连接 MySQL
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command


# ============ MySQL 连接配置（改成你自己的账号密码） ============
DB_CONFIG = {
    "host": "127.0.0.1",          # MySQL 地址，本机就是 127.0.0.1 / localhost
    "port": 3306,                 # MySQL 端口，默认 3306
    "user": "root",               # 用户名
    "password": "root",           # 密码（与安装时设置的 root 密码一致）
    "database": "customer_service",  # 数据库名（init_db 会自动创建）
    "charset": "utf8mb4",         # 字符集，支持中文
    "cursorclass": pymysql.cursors.DictCursor,  # 查询结果按列名取值，直接返回 dict
}


# 1.定义流程图全局状态
class SupportState(TypedDict):
    customer_id: str
    customer_info: dict
    messages: Annotated[list, lambda x, y: x + y]  # 追加合并
    issue_resolved: bool  # 问题是否解决


# 2.数据库初始化函数
def init_db():
    # 2.1 先不指定数据库连接一次，目的是创建数据库（幂等，重复执行不会报错）
    conn = pymysql.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
            )
        conn.commit()
    finally:
        conn.close()

    # 2.2 连接指定数据库，建表 + 灌数据
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            # MySQL 中 TEXT 不能直接做主键（需指定长度），改用 VARCHAR
            create_sql = """
            CREATE TABLE IF NOT EXISTS customer (
                customer_id VARCHAR(32) PRIMARY KEY,
                name VARCHAR(64),
                email VARCHAR(128),
                membership_level VARCHAR(32),
                account_status VARCHAR(32)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
            cur.execute(create_sql)

            # 10 条测试数据：customer_id, name, email, membership_level, account_status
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
                ("CUST010", "林十二", "lin12@126.com", "金牌会员", "正常"),
            ]
            # MySQL 用 INSERT IGNORE 替代 SQLite 的 INSERT OR IGNORE（主键冲突就跳过）
            insert_sql = """
            INSERT IGNORE INTO customer
            (customer_id,name,email,membership_level,account_status) VALUES(%s,%s,%s,%s,%s)
            """
            cur.executemany(insert_sql, test_data)  # 批量写入，%s 占位防注入
        conn.commit()  # 提交事务
    finally:
        conn.close()   # 关连接


# 2.数据库查询工具函数（纯工具，不碰图状态）
def lookup_customer_info(customer_id: str) -> dict:
    """查询客户信息，从 MySQL 数据库读取
    :param customer_id:需要查询的客户编号
    return：返回客户信息字典，查询不到则返回携带 error 的标识字典
    """
    print(f"===正在查询客户ID：{customer_id} 的信息！！！！")
    time.sleep(1)  # 模拟查询耗时

    try:
        conn = pymysql.connect(**DB_CONFIG)  # DictCursor 已在 DB_CONFIG 里配置
        try:
            with conn.cursor() as cur:
                sql = "select customer_id,name,email,membership_level,account_status from customer where customer_id=%s"
                cur.execute(sql, (customer_id,))
                row = cur.fetchone()  # 取第一条，无数据返回 None
        finally:
            conn.close()

        if row:
            customer_info = dict(row)
            print(f"找到客户信息：{customer_info}")
        else:
            print(f"没有找到客户ID：{customer_id} 的信息！！！！")
            customer_info = {"error": "客户信息未找到！！！"}  # 哨兵：用 error 键标记“没查到”
    except Exception as e:
        print(f"数据库查询异常：{str(e)}")
        customer_info = {"error": "数据库访问失败！！！"}  # 异常也统一成 error 字典
    return customer_info


# 定义客户信息查询工具节点：
def customer_lookup_tool(state: SupportState) -> Command[SupportState]:
    print("======执行节点：customer_lookup_tool====")
    customer_id = state["customer_id"]          # 接收：从 state 读 customer_id
    customer_info = lookup_customer_info(customer_id)  # 调工具函数查库
    # 返回 Command：更新 customer_info 和 messages，并固定跳转到 support_agent
    return Command(
        update={
            "customer_info": customer_info,  # 改 state 的 customer_info 字段
            "messages": [("system", f"已查询客户：{customer_id} 的信息！！！！")],  # 追加一条 system 消息
        },
        goto="support_agent",  # 固定下一跳
    )


# 定义客服代理节点：
def support_agent(state: SupportState) -> Command[SupportState]:
    print("===执行节点：support_agent====")
    customer_info = state["customer_info"]  # 接收：读查询结果
    messages = state["messages"]            # 接收：读消息（本节点实际未再用 messages，仅读出）

    # 条件分支1：customer_info 里带 error 键 = 没查到/查询失败
    if "error" in customer_info:
        response = "抱歉，我们无法找到您的客户信息，请您确认提供的客户ID是否正确！！！"
        next_node = END           # 查不到 → 直接结束，不再进入 issue_resolved
    else:
        membership_level = customer_info.get("membership_level", "未知")
        name = customer_info.get("name", "客户")

        # 条件分支2：按会员等级生成不同话术（只影响回复文本，不影响路由）
        if membership_level == "金牌会员":
            response = f"尊敬的金牌会员：{name}，您好，我们非常重视您的问题，将优先为您处理！！！"
        elif membership_level == "银牌会员":
            response = f"尊敬的银牌会员：{name}，您好，我们非常重视您的问题，将优先为您处理！！！"
        elif membership_level == "铜牌会员":
            response = f"{name}，您好，我们会尽快给您解决问题！！！"
        else:
            # 兜底（含“普通会员”等其他等级）
            response = f"{name}，您好，感谢您的咨询。"

        response += "\n\n我们已经收到您的问题，正在为您处理...."  # 追加通用结尾
        next_node = "issue_resolved"  # 查到客户 → 继续进入问题解决节点

    # 返回 Command：只更新 messages（追加 assistant 回复），goto 用上面的变量动态决定
    return Command(
        update={
            "messages": [("assistant", response)]
        },
        goto=next_node,  # 动态路由：END 或 issue_resolved
    )


# 问题解决器：
def issue_resolved(state: SupportState) -> Command[SupportState]:
    print("====执行节点：issue_resolved====")
    print("正在分析和解决客户问题。....")
    time.sleep(1)
    resolved = random.choice([True, False])  # 随机模拟解决结果
    # 条件分支3：resolved 为真/假，只影响回复文本与 issue_resolved，不影响路由（都去 END）
    if resolved:
        response = "您的问题已成功解决，如果还有其他需要帮助的地方，请随时告诉我们！！！"
        issue_resolved_flag = True
    else:
        response = "我们正在进一步处理您的问题，稍后会有专员与您联系..."
        issue_resolved_flag = False
    return Command(
        update={
            "messages": [("system", response)],
            "issue_resolved": issue_resolved_flag,  # 更新状态里的 issue_resolved 字段
        },
        goto=END,  # 固定结束
    )


def main():
    print("=========command工具内部状态更新演示===MySQL数据库版本-------")
    init_db()  # 先建库、灌数据

    builder = StateGraph(SupportState)

    builder.add_node("customer_lookup_tool", customer_lookup_tool)
    builder.add_node("support_agent", support_agent)
    builder.add_node("issue_resolved", issue_resolved)
    builder.add_edge(START, "customer_lookup_tool")  # 只有入口静态边，其余跳转都靠 Command.goto

    graph = builder.compile()

    # 测试1：金牌会员（CUST001 是“金牌会员”）
    print("测试1：金牌会员客户：")
    initial_state = {
        "customer_id": "CUST001",
        "customer_info": {},
        "messages": [("user", "我需要查询我的账户信息")],
        "issue_resolved": False,
    }
    print(f"初始状态：{initial_state}")
    result = graph.invoke(initial_state)
    print("最终状态：", result)
    print("=" * 150)

    # 测试2：不存在的客户（CUST999 在库里没有 → 触发 error 分支，直接 END）
    print("测试2：不存在的客户：")
    initial_state = {
        "customer_id": "CUST999",
        "customer_info": {},
        "messages": [("user", "我需要查询我的账户信息")],
        "issue_resolved": False,
    }
    print(f"初始状态：{initial_state}")
    result = graph.invoke(initial_state)
    print("最终状态：", result)
    print("=" * 150)

    # 测试3：普通会员（CUST009 是“普通会员”）
    print("测试3：普通会员用户：")
    initial_state = {
        "customer_id": "CUST009",
        "customer_info": {},
        "messages": [("user", "我需要查询我的账户信息")],
        "issue_resolved": False,
    }
    print(f"初始状态：{initial_state}")
    result = graph.invoke(initial_state)
    print("最终状态：", result)
    print("=" * 150)


if __name__ == '__main__':
    main()
