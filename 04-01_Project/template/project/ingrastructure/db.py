#mysql\业务库 初始化
import argparse
import functools
import logging
import re
from datetime import datetime, date, time, timedelta
from typing import Any

import pymysql
from _decimal import Decimal
from pymysql.constants.FIELD_TYPE import DECIMAL
from pymysql.cursors import DictCursor

from ingrastructure.config import (
    MYSQL_ALLOW_FORCE,
    MYSQL_CHARSET,
    MYSQL_CONNECT_TIMEOUT,
    MYSQL_DATABASE,
    MYSQL_HOST,
    MYSQL_READ_TIMEOUT,
    MYSQL_SEED_DEMO,
    MYSQL_USER,
    QUERY_TIMEOUT_SECONDS,
    ROOT_DIR,
    ensure_dirs,
    mysql_dsn_safe, MYSQL_PORT, MYSQL_PASSWORD,
)

from ingrastructure.dataset import  BUSINESS_TABLES,SCHEMA_VERSION,TABLE_LABELS
from ingrastructure.send import seed_database


#1.获取当前模块的日志对讲
LOGGER = logging.getLogger(__name__)
SCHEMA_FILE=ROOT_DIR / "database" / "schema.sql"
MAX_ROWS_DEFAULT=200


#2.定义异常类，专门表示查询相关的错误
class QueryError(RuntimeError):
    def __init__(self,friendly:str,*,code:int=0,detail:str="",connection_error:bool =False)->None:
        super().__init__(friendly)
        self.friendly = friendly
        self.code = code
        self.detail = detail
        self.connection_error = connection_error
#定义私有函数 把pymysql的原始异常 翻译成用户能看懂的中文错误
def _firendly_mysql_error(exc:pymysql.MySQLError)->QueryError:
    #从异常参数里面获取第一个作为错误码 不是整数就当0处理
    code = int(exc.args[0]) if exc.args and isinstance(exc.args[0], int) else 0
    #把异常转成字符串 作为原始详情保存下来
    detail = str(exc)
    #定义错误码在中文提示的映射自带呢
    messages={
        1045:"数据库鉴权失败，请检查 MYSQL_USER /MYSQL_PASSWORD",
        1049:"数据库不能再，请检查 MYSQL_DATABASE 或者 MYSQL_URL",
        1054:"查询引用了不存在的字段，模型生成的sql需要调整",
        1064:"SQL语法不符合MYSQL 模型生成的查询 未通过数据库校验",
        1142:"当前数据库账号没有该表的查询权限",
        1146:"查询了不存在对的表！！！",
        1044:"当前数据库账号没有访问该库的权限",
        2003:"无法连接MYSQL,请确认数据库服务已经启动且地址端口正确",
        2006:"MYSQL连接已经断开，请稍后重试",
        2013:"MYSQL连接超时，请检查网络和数据库负载",
        1792:"当前连接是只读事务，不允许执行写操作。",
        3024:"查询执行超时时间限制，请缩小时间范围或者增加过滤条件"
    }
    connection_codes={1045,1049,1044,2003,2006,2013}
    friendly = messages.get(code, f"查询执行失败（mysql错误码{code or '未知'}）")
    return QueryError(
        friendly,
        code=code,
        detail=detail,
        connection_error= code in connection_codes,
    )
#定义连接函数
def _connect(*,with_database:bool=True)->pymysql.Connection:
    kwargs:dict[str,Any]={
        "host":MYSQL_HOST,
        "port":MYSQL_PORT,
        "user":MYSQL_USER,
        "password":MYSQL_PASSWORD,
        "charset":MYSQL_CHARSET,
        "connect_timeout":MYSQL_CONNECT_TIMEOUT,
        "read_timeout":MYSQL_READ_TIMEOUT,
        "write_timeout":MYSQL_READ_TIMEOUT,
        "autocommit":False,
        "cursorclass":DictCursor,
    }
    #如果要求带数据库 就把数据库名加进参数
    if with_database:
        kwargs["database"] = MYSQL_DATABASE
    #建立mysql的连接
    try:
        return pymysql.connect(**kwargs)
    except pymysql.MySQLError as exc:
        raise _firendly_mysql_error(exc) from exc

#定义函数 把整段建表脚本 按照分好 拆分成一条条独立的语句
def _split_sql(script:str)->list[str]:
    statements:list[str] = []
    buffer:list[str] = []
    quote=""
    i=0
    length = len(script)
    while i < length:
        char = script[i]
        if  quote:
            buffer.append(char)
            if char=="\\" and quote !="" and i+1 < length:
                buffer.append(script[i+1])
                i+=2
                continue
            if char==quote:
                if i+1 <length and script[i+1]==quote:
                    buffer.append(script[i+1])
                    i+=2
                    continue
                quote=""
            i+=1
            continue
        if char in{"'",'"',"`"}:
            quote=char
            buffer.append(char)
            i+=1
            continue
        if char=="#":
                while i <length and script[i] !="\n":
                    i+=1
                continue
        if char=="-" and i+1 < length and script[i+1]=="-":
            if i+2 >=length or script[i+2].isspace():
                while i<length and script[i]!="\n":
                    i+=1
                continue
        if char=="/" and i+1 < length and script[i+1]=="*":
            i+=2
            while i+1<length and not (script[i]=="*" and script[i+1]=="/"):
                i+=1
            i+=2
            continue
        if char==";":
            statement="".join(buffer).strip()
            if statement:
                statements.append(statement)
            buffer=[]
            i+=1
            continue
        buffer.append(char)
        i+= 1
    tail= "".join(buffer).strip()
    if tail:
        statements.append(tail)
    return statements

#定义函数 读取建表脚本 并逐条执行
def _execute_schema(conn:pymysql.Connection)->None:
    if not SCHEMA_FILE.exists():
        raise RuntimeError(f"缺少数据库结构文件：{SCHEMA_FILE}")
    script = SCHEMA_FILE.read_text(encoding="utf-8")
    statements = _split_sql(script)
    with conn.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)
    conn.commit()

#定义函数 创建数据库本身 如果不存在 才创建
def _create_database()->None:
    if not re.fullmatch(f"[A-Za-z-0-9_]+",MYSQL_DATABASE):
        raise ValueError("MYSQL_DATABASE 只能包含字符、数字、和下划线")
    conn = _connect(with_database=False)
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}`"
                           f"DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            conn.commit()
    finally:
        conn.close()

#定义函数：查询当前数据库里存在哪些业务表
def _existing_tables(conn:pymysql.Connection)->set[str]:
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT TABLE_NAME AS table_name FROM information_schema.TABLES "
            " WHERE TABLE_SCHEMA= %s AND TABLE_TYPE='BASE TABLE'",
                       (MYSQL_DATABASE,),
        )
        return  {str(row["table_name"]) for row in cursor.fetchall()}

#定义函数统计表里面有多少条数据
def _count_table(conn:pymysql.Connection,table:str)->int:
    if table not in BUSINESS_TABLES:
        raise ValueError(f"未知表：{table}")
    with conn.cursor() as cursor:
        cursor.execute(f"SELECT COUNT(*) AS row_count FROM `{table}`")
        row = cursor.fetchone() or {}
        return int(row.get("row_count") or 0)

#定义函数：删除全部业务表和元数据库 重建的时候用
def _drop_business_table(conn:pymysql.Connection)->None:
    with conn.cursor() as cursor:
        cursor.execute("SET FOREIGN_KEY_CHECKS =0")
        for table in("app_meta",*reversed(BUSINESS_TABLES)):
            cursor.execute(f"DROP TABLE IF EXISTS `{table}`")
        cursor.execute("SET FOREIGN_KEY_CHECKS =1")
    conn.commit()

#定义函数 往app_meta表写入或者更新一条元数据
def _set_meta(conn:pymysql.Connection,key:str,value:str)->None:
    with conn.cursor() as cursor:
        cursor.execute("INSERT INTO app_meta(meta_key,meta_value) VALUES (%s,%s)"
                       "ON DUPLICATE KEY UPDATE meta_value=VALUES(meta_value)",
                       (key[:64],value[:255]),)
    conn.commit()

#定义函数 初始化入口函数
def init_db(force:bool=False)->None:
    ensure_dirs()
    if force and not MYSQL_ALLOW_FORCE:
        raise RuntimeError("force会删除业务表，请先设置MYSQL_ALLOW_FORCE=true")
    _create_database()
    conn = _connect()
    try:
        if force:
            LOGGER.warning("MYSQL_ALLOW_FORCE=true 正在重建业务表")
            _drop_business_table(conn)
        _execute_schema(conn)
        tables = _existing_tables(conn)
        missing = [table for table in BUSINESS_TABLES if table not in tables]
        if missing:
            raise RuntimeError(f"数据结构不完整，缺少表：{','.join(missing)}")
        counts = {table: _count_table(conn, table) for table in BUSINESS_TABLES}
        if all(count == 0 for count in counts.values()):
            if MYSQL_SEED_DEMO:
                seed_database(conn)
                _set_meta(conn, "seed_mode", "demo")
                LOGGER.info("数据库为空，已写入%d章业务表的示例数据", len(counts))
            else:
                LOGGER.warning("数据库为空且MYSQL_SEED_DEMO=false 跳过示例数据")
        elif any(count == 0 for count in counts.values()):
            LOGGER.warning("检测到部分业务表为空，为保证数据一致性，不自动写入示例数据！！！")
        _set_meta(conn, "schema_version", SCHEMA_VERSION)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    schema_text.cache_clear()

#定义私有函数 把数据库里特殊类型转成json能序列化的类型
def _json_safe(value:Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value,(datetime,date,time)):
        return  value.isoformat()
    if isinstance(value,timedelta):
        return str(value)
    if isinstance(value,bytes):
        return value.decode("utf-8",errors="replace")
    return value


#定义函数 把一行查询结果里的每个值都做一次JSON安全转换
def _normalize_row(row:dict[str,Any])->dict[str,Any]:
    return {str(key):_json_safe(value)for key,value in row.items()}

#定义查询函数 执行sql并返回给执行问数使用的结果
def run_query(
        sql:str,
        max_rows:int=MAX_ROWS_DEFAULT,
        timeout_seconds:float | None=None,
)->list[dict[str,Any]]:
    limit = max(1, int(max_rows))
    timeout = QUERY_TIMEOUT_SECONDS if timeout_seconds is None else float(timeout_seconds)
    timeout_ms = max(1, int(timeout * 1000))
    conn = _connect()
    
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"SET SESSION MAX_EXECUTION_TIME= {timeout_ms}")
            cursor.execute("START TRANSACTION READ ONLY")
            cursor.execute(sql)
            rows = cursor.fetchmany(limit)
        conn.rollback()
        return [_normalize_row(row) for row in rows]
    except pymysql.MySQLError as exc:
        try:
            conn.rollback()
        except Exception:
            pass
        raise _firendly_mysql_error(exc) from exc
    finally:
        conn.close()
    
#定义函数 统计订单表有多少行
def count_orders()->int:
    con = _connect()
    try:
        return _count_table(con,"orders")
    finally:
        con.close()
#定义函数 统计指定业务表的函数
def count_rows(table:str)->int:
    con = _connect()
    try:
        return _count_table(con,table)
    finally:
        con.close()

#定义函数 返回当前数据库里真实存在的业务表明列表
def table_names()->list[str]:
    try:
        conn = _connect()
        try:
            existing = _existing_tables(conn)
        finally:
            conn.close()
        return [table for table in BUSINESS_TABLES if table in existing]
    except QueryError:
        return  list(BUSINESS_TABLES)

#定义私有函数 生成兜底版数据库结构说明 连接不上数据库的时候使用
def _fallback_schema_text()->str:
    table_lines=[
        f"表名：{table}（{TABLE_LABELS.get(table,table)}）"
        for table in BUSINESS_TABLES
    ]
    return "\n".join(
        [
            *table_lines,
            # 拼接核心表关联说明
            # 关系1：orders.customer_)id 指向customer.id一个客户可以有多个订单
            # 关系二：order_items.order_id指向order.id一个订单可以有多条商品明细
            "核心关联：customer.id←orders.customer_id；orders.id ← order_items.order_id；"
            "products.id←order_items.product_id；orders.id←payments/shipments/invoices/tickets.order_id；"
            "products.id ← product_suppliers/inventory/inventory_movements/purchase_orer_items；"
            "suppliers.id←purchase_orders.supplier_id；warehouses.id←shipments/inventory_movements/"
            "purchase_orders/stock_transfers；employess.id←customer_followups/expenses/tickets/ticket+replies；"
            "customers.id←customer_address/customer_followups/coupon_usages/product_reviews/tickets。",
            # 拼接乸指标口径说明
            "业务口径：有效销售额只统计 orders.status='paid' 的amount；实收金额看 payments.status='success'；"
            "退款率= refunds.amount / 已支付订单金额；"
            "本月使用 CURDATE() 和 DATE_FORMAT(order_date,'%Y-%m')。",
            # 拼接SQL的语法注意事项：
            "MYSQL 注意：遵守 ONLY_FULL_GROUP_BY: 目标、退款、支付、发货、明细 先聚合再join 避免fanout；"
            "rank 等保留字加反引号；只允许SELECT/WITH 并带LIMIT ",
        ]
    )


#使用装饰器缓存结果：最大缓存1份  避免每次都查系统表
@functools.lru_cache(maxsize=1)
def schema_text()->str:
    try:
        conn = _connect()
        try:
            with conn.cursor() as cursor:
                placeholders = ", ".join(["%s"] * len(BUSINESS_TABLES))
                cursor.execute(
                    "SELECT TABLE_NAME AS table_name, COLUMN_NAME AS column_name, "
                    "COLUMN_TYPE AS column_type, IS_NULLABLE AS is_nullable, "
                    "COLUMN_KEY AS column_key, COLUMN_COMMENT AS column_comment "
                    "FROM information_schema.COLUMNS "
                    f"WHERE TABLE_SCHEMA = %s AND TABLE_NAME IN ({placeholders}) "
                    "ORDER BY FIELD(TABLE_NAME,"
                    + ", ".join(["%s"] * len(BUSINESS_TABLES))
                    + "), ORDINAL_POSITION",
                    (MYSQL_DATABASE, *BUSINESS_TABLES, *BUSINESS_TABLES),
                )
                rows = cursor.fetchall()
        finally:
            conn.close()
    except Exception:
        return _fallback_schema_text()
    if not rows:
        return _fallback_schema_text()
    grouped:dict[str,list[dict[str,Any]]]={table:[] for table in BUSINESS_TABLES}
    for row in rows:
        grouped.setdefault(str(row["table_name"]),[]).append(row)
    lines:list[str]=[]
    for table in BUSINESS_TABLES:
        columns = grouped.get(table) or []
        if not columns:
            continue
        lines.append(f"表名：{table}（{TABLE_LABELS.get(table,table)}）")
        parts=[]
        for column in columns:
            name = str(column["column_name"])
            col_type = str(column["column_type"])
            comment = str(column.get("column_comment") or "").strip()
            key = "PK" if str(column.get("column_key") or "") == "PRI" else ""
            nullable = "" if str(column.get("is_nullable") or "") == "YES" else "NOT NULL"
            parts.append(f"{name} {col_type}{key}{nullable}{(' ' +comment) if comment else ''}")
        lines.append("字段："+"：".join(parts))
    lines.append(
        "业务口径：有效销售额只统计 orders.status='paid'的orders.amount；"
        "实收金额统计 payments.status='success' 的payments.amount；"
        "退款率= refunds.amount / 同期已支付订单金额；客单价=已支付订单金额 / 已支付订单数；"
        "目标完成率= 当月有效销售额 /  targets.target_amount；库存预警取最新的 snapshot_date；"
        "库存变动看 inventory_movements；商品评价看 product_reviews；客服工单看 tickets/ticket_replies；"
        "采购看 purchase_orders/purchase_order_items；调拨看 stock_trnsfers/stock_transfer_items。"
    )
    lines.append(
        "核心关联：customers.id ← orders.customer_id；orders.id ← order_items.order_id；"
        "products.id ← order_items.product_id；orders.id ←payment/shipments/invoices/tickets.order_id；"
        "suppliers.id ← purchase_orders.supplier_id；warehouses.id ← shipments/inventory_movements/purchase_orders/stock_trnsfers；"
        "employess.id ← customer_followups/exxpenses/tickets/ticket_replies。 "
    )
    lines.append(
        "MYSQL提示：使用DATE_FORMAT(order_date,'%Y-%m') 做月份分组，使用CURDATE()、DATE_SUB(CURDATE(),INTERVAL n MONTH)；"
        "遵守 ONLY_FULL_GROUP_BY；targets/refunds/payments/order_items 先按订单或区域+月份聚合再 JOIN，避免fanout；"
        "`rank` 等保留字加反引号；只生成单条SELECT/WITH，并太LIMIT。"
    )
    return "\n".join(lines)


if __name__ == '__main__':
    #1.创建命令行参数解释器 描述写成初始化业务库
    parser = argparse.ArgumentParser(description="初始化智能问数 MYSQL 业务库")
    #添加 --force参数
    parser.add_argument("--force",action="store_true",help="删除业务表并重建（需 MYSQL_ALLOW_FORCE=true）")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(levelname)s %(message)s")
    init_db(force=args.force)
    print(f"Mysql:  {mysql_dsn_safe()}")
    for name in table_names():
        print(f"  {name}: {count_rows(name)}")