# 这个是 Python 的未来导入声明，用来支持“前向引用”注解
# 简单说：在类定义里面写自己这个类作为类型提示，老版本会报错，加这个就可以正常写
from __future__ import annotations
# 导入 logging 模块，用来输出日志，方便我们看程序运行、报错信息
import logging
# 导入 random 随机模块，后面生成模拟业务数据要用
import random
# 从 collections 导入 Counter，是一个统计计数工具，统计元素出现次数
from collections import Counter
# 从 datetime 包导入日期、时间、时间差相关类，用来生成月份、日期数据
from datetime import date, datetime, time, timedelta
# 导入 Any 类型注解，表示任意类型，类型检查的时候不限制这个变量是什么类型
from typing import Any

# 从同目录下的 dataset 文件导入一大堆预先定义好的常量列表
# 这些都是我们业务的基础字典：部门、商品、区域、客户、渠道、供应商等等，是种子数据原材料
from .dataset import (
    BUDGET_DEPARTMENTS,        # 预算部门列表，用来生成预算表里的部门名称
    BUSINESS_TABLES,           # 全部业务表名清单，幂等判断用，控制种子数据只跑一次
    CARRIERS,                  # 物流承运商，订单发货、物流跟踪场景使用
    CATEGORY_MASTER,           # 商品一级/二级分类主数据，商品分类维度
    CHANNELS,                  # 销售渠道：线上商城、门店、社群等
    COUPON_NAMES,              # 优惠券名称，生成营销优惠数据
    CUSTOMER_NAMES,            # 客户名称池子，随机生成客户基础信息
    DISTRICTS,                 # 区县，搭配城市、区域做地址维度
    EMPLOYEE_EXTRA_NAMES,      # 员工备用名字，扩充员工姓名池
    EMPLOYEE_ROLES,            # 员工岗位角色，销售、客服、仓管等
    EXPENSE_TYPES,             # 费用类型，用于费用、报销模拟数据
    FOLLOWUP_CHANNELS,         # 客户跟进渠道：电话、企微、线下拜访
    FOLLOWUP_CONTENTS,         # 跟进内容话术，客户跟进记录
    FOLLOWUP_RESULTS,          # 跟进结果：成交、意向流失、待回访
    MARKETING_CAMPAIGN_MASTER,# 营销活动主数据，大促、节日活动
    PAYMENT_METHODS,           # 支付方式：微信、支付宝、银行卡、现金
    PRODUCTS,                  # 商品基础池，商品名称、规格等核心种子
    PROMOTION_MASTER,          # 促销方案主数据，满减、折扣等
    REFUND_REASONS,            # 退款原因：质量问题、不想要、发错货
    REGION_CITIES,             # 城市清单，区域维度下的城市
    REGION_MASTER,             # 区域主数据，区域编码+名称，用于区域分析
    REGIONS,                   # 大区，比如华南、华东、华北，大盘分析维度
    REVIEW_CONTENTS,           # 评价内容，客户商品评价文本
    ROADS,                     # 道路名称，收货地址辅助字段
    SEGMENTS,                  # 客户分层标签：高价值、潜力、流失客户
    STORE_TYPES,               # 门店类型：直营、加盟、体验店
    SUPPLIER_MASTER,           # 供应商主数据，采购入库关联供应商
    TICKET_CATEGORIES,         # 工单分类：售后、咨询、投诉
    TICKET_REPLY_CONTENTS,     # 客服工单回复话术
    TICKET_SUBJECTS,           # 工单标题主题池
    WAREHOUSE_MASTER,          # 仓库主数据，各个仓库信息，库存、出库入库使用
)

# 获取一个日志对象，名字固定为 LOGGER，后面打印日志统一用它
LOGGER = logging.getLogger(__name__)

# 定义内部函数 _month_sequence，下划线开头代表私有函数，外部尽量不要直接调用
# 参数 count：要生成多少个月份；today：基准日期，以这个日期为终点往前推月份
# 返回值：列表，元素是 YYYY-MM 格式的月份字符串，时间从小到大升序
def _month_sequence(count: int, today: date) -> list[str]:
    """返回截至 today 的连续月份，格式 YYYY-MM，按时间升序。"""
    # 取出基准日期的年、月，作为我们往前推算的起点
    year, month = today.year, today.month
    # 新建空列表 months，用来存放我们生成好的月份字符串
    months: list[str] = []
    # 循环 count 次，也就是我们一共要生成 count 个月份
    for _ in range(count):
        # 把当前的年、月格式化成 4 位年 + 2 位月，例如 "2026-12"，追加到列表
        months.append(f"{year:04d}-{month:02d}")
        # 月份减一，往上个月走
        month -= 1
        # 判断：如果月份减到 0 了，说明要跨年了，比如 1 月减 1 变成 0
        if month == 0:
            # 月份重置为 12 月
            month = 12
            # 年份减 1，回到上一年
            year -= 1
    # 注意：我们刚才循环是从最近月份往前加，列表顺序是从新到旧
    # reversed 翻转列表，变成从早到晚升序，再返回
    return list(reversed(months))


# 定义私有函数 _is_empty_database，判断数据库是不是空的，能不能写入演示数据
# 参数 cursor：数据库游标，用来执行 SQL、拿结果
# 返回布尔值：True 代表全部业务表都为空，可以初始化；False 任意一张表有数据，就不初始化
def _is_empty_database(cursor: Any) -> bool:
    """所有业务表都没有数据时，才允许写入演示数据。"""
    # 循环遍历 BUSINESS_TABLES，这个变量里面是我们全部业务表表名清单
    for table in BUSINESS_TABLES:
        # 写一条 SQL：从当前这张表拿一条数据，LIMIT 1 只要一条，提高速度，不用查全表
        # 反引号是 MySQL 习惯，表名避免和关键字冲突
        cursor.execute(f"SELECT 1 FROM `{table}` LIMIT 1")
        # fetchone 取出查询结果的第一行；如果不是 None，代表表里面已经存在数据
        if cursor.fetchone() is not None:
            # 只要任意一张表查到数据，直接返回 False，不做初始化
            return False
    # 循环跑完，所有业务表都没有查到数据，返回 True，允许写入种子数据
    return True


# 私有函数 _fetch_ids，从指定表里面读取全部 id，返回 id 整数列表
# 参数 cursor：数据库游标；table：目标表名字
# 返回：表里面所有 id 组成的整数列表，并且按 id 从小到大排序
def _fetch_ids(cursor: Any, table: str) -> list[int]:
    # 执行 SQL，只查询 id 字段，并且按 id 升序排序
    cursor.execute(f"SELECT id FROM `{table}` ORDER BY id")
    # fetchall 拿到全部行，循环每一行，取出 id，转成 int，组装成列表返回
    # 这里假设游标返回的行是字典形式，可以用 row["id"] 取字段
    return [int(row["id"]) for row in cursor.fetchall()]



# 定义私有函数，下划线开头，只在本模块内部调用
# 功能：初始化组织类基础数据：区域、品类、供应商、仓库、门店、员工（注释写在文档字符串）
# cursor：数据库游标，用来执行SQL；rng：独立随机生成器，保证种子固定、结果可复现；today：基准日期；返回值None，只写库不返回数据
def _seed_organization(cursor: Any, rng: random.Random, today: date) -> None:
    """区域、品类、供应商、仓库、门店、员工。"""
    # executemany 批量插入，比循环单条execute性能高很多，适合批量种子数据
    cursor.executemany(
        # 插入 regions 区域表，字段依次：id、区域编码、区域名称、负责人名字、成立日期
        "INSERT INTO regions (id, region_code, region_name, manager_name, founded_date) "
        "VALUES (%s, %s, %s, %s, %s)",
        # 列表推导式，遍历 REGION_MASTER，从 1 开始编号，组装每一行要插入的元组
        [
            (idx, code, name, manager, founded)
            for idx, (code, name, manager, founded) in enumerate(REGION_MASTER, start=1)
        ],
    )
    # 执行查询，拿到区域表里面的 id 和区域名称，用来后面做关联
    cursor.execute("SELECT id, region_name FROM regions")
    # 字典推导式：key 是区域名字字符串，value 是对应的主键id，方便后面根据区域名称快速拿到id
    region_ids = {str(row["region_name"]): int(row["id"]) for row in cursor.fetchall()}

    # 构造品类名字 → 品类id 的映射字典，后面插入品类的时候找父id要用
    category_ids = {
        name: idx
        # 遍历 CATEGORY_MASTER，从 1 开始分配id，把元组里面的 name 拿出来当key
        for idx, (name, _parent, _level, _description) in enumerate(CATEGORY_MASTER, start=1)
    }
    # 批量插入 categories 商品分类表，字段：id、分类名称、父分类id、分类层级、描述、创建时间
    cursor.executemany(
        "INSERT INTO categories (id, category_name, parent_id, category_level, description, "
        "created_at) VALUES (%s, %s, %s, %s, %s, %s)",
        # 遍历每一条品类主数据，组装插入行
        [
            (
                # 取出预先分配好的品类id
                category_ids[name],
                # 分类名称
                name,
                # 如果有父分类，就从映射字典取出父id；没有父分类（一级分类）就填 None
                category_ids[parent] if parent else None,
                # 分类层级，比如一级是 1，二级是 2
                level,
                # 分类描述
                description,
                # 创建时间，统一使用传入的基准日期 today
                today,
            )
            for name, parent, level, description in CATEGORY_MASTER
        ],
    )

    # 新建空列表 supplier_rows，用来存放所有供应商待插入的数据行
    supplier_rows = []
    # 循环遍历 SUPPLIER_MASTER 供应商主数据，从 1 开始分配主键id
    for idx, (code, name, contact, region, rating, status, created_at) in enumerate(
        SUPPLIER_MASTER, start=1
    ):
        # 往列表追加一条供应商数据元组
        supplier_rows.append(
            (
                # 供应商主键id
                idx,
                # 供应商编码
                code,
                # 供应商名称
                name,
                # 对接联系人
                contact,
                # 模拟手机号：固定开头 13，后面随机 9 位数字，用传入的 rng 保证可复现
                f"13{rng.randint(100000000, 999999999)}",
                # 模拟邮箱，supplier 加三位序号，统一后缀 example.com
                f"supplier{idx:03d}@example.com",
                # 所属区域
                region,
                # 供应商评分
                rating,
                # 供应商状态，启用/停用之类
                status,
                # 这条记录创建时间
                created_at,
            )
        )
    # 批量执行供应商插入，一次性把 supplier_rows 全部写入 suppliers 表
    cursor.executemany(
        "INSERT INTO suppliers (id, supplier_code, supplier_name, contact_name, phone, email, "
        "region, rating, status, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        supplier_rows,
    )

    # 定义空列表 warehouse_rows，用来临时存放所有仓库待插入的行数据
    warehouse_rows = []

    # enumerate 遍历 WAREHOUSE_MASTER 仓库主数据常量集合
    # start=1：让循环下标从 1 开始，这个下标后面直接作为仓库主键 id
    # 依次解包元组里面的值：code仓库编码、name仓库名称、region大区、city城市、manager负责人、capacity库容、created_at创建时间
    for idx, (code, name, region, city, manager, capacity, created_at) in enumerate(
            WAREHOUSE_MASTER, start=1
    ):
        # 把组装好的一条仓库记录追加到 warehouse_rows 列表里面
        warehouse_rows.append(
            (
                idx,  # 仓库主键 ID，用循环序号，从1自增
                code,  # 仓库编码，取自预定义主数据
                name,  # 仓库名称，取自预定义主数据
                region,  # 所属大区，比如华南、华东，取自主数据
                city,  # 所在城市，取自主数据
                f"{city}市物流园区{rng.randint(1, 20)}号",  # 拼接模拟地址：城市+物流园区+随机门牌号；rng是固定种子随机器，保证每次跑结果一致
                capacity,  # 仓库库容，代表最大存储量，取自主数据
                manager,  # 仓库负责人名字，取自主数据
                "active",  # 仓库状态，固定写 active，代表启用
                created_at,  # 这条记录创建时间，取自主数据
            )
        )

    # 调用游标的 executemany 方法，批量插入多条仓库数据
    cursor.executemany(
        # 写 INSERT SQL，目标表是 warehouses
        # 字段顺序和我们上面元组顺序严格对应：id、仓库编码、仓库名称、大区、城市、地址、库容、负责人、状态、创建时间
        "INSERT INTO warehouses (id, warehouse_code, warehouse_name, region, city, address, "
        "capacity, manager_name, status, created_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        warehouse_rows,  # 第二个参数，传入我们提前组装好的全部仓库行列表，一次性交给数据库
    )

    # 定义空列表 store_rows，用来在内存中缓存所有门店待插入的数据，攒够一批再批量入库
    store_rows = []
    # 手动定义门店编号起点 store_id，从 1 开始，作为门店主键
    store_id = 1
    # 循环遍历 REGIONS 里面每一个大区，比如华东、华南、华北，按大区生成门店
    for region in REGIONS:
        # 根据当前大区，从 REGION_CITIES 字典取出这个大区下面对应的城市列表
        cities = REGION_CITIES[region]
        # 遍历 STORE_TYPES 门店类型，slot 是当前循环的序号，store_type 是门店类型名称
        for slot, store_type in enumerate(STORE_TYPES):
            # 把一条门店数据打包成元组，追加到 store_rows 列表
            store_rows.append(
                (
                    store_id,  # 门店主键 id，我们自己控制自增
                    # 门店编码：ST + 区域id + 序号，格式化固定两位，方便识别
                    f"ST-{region_ids.get(region, 0):02d}-{slot + 1:02d}",
                    # 门店名称：大区+城市+门店类型，拼接出模拟店名
                    f"{region}{cities[slot % len(cities)]}{store_type}",
                    region,  # 所属大区名称
                    cities[slot % len(cities)],  # 所在城市，取当前大区城市列表，取模循环复用城市
                    store_type,  # 门店类型，取自 STORE_TYPES，比如直营、加盟
                    # 开业日期：基准日期往前随机推 180～2600 天，模拟不同时间开店
                    today - timedelta(days=rng.randint(180, 2600)),
                    round(rng.uniform(120, 1200), 2),  # 门店面积，随机 120 到 1200 平方，保留两位小数
                    rng.randint(6, 40),  # 门店员工数量，随机整数，范围 6～40 人
                    "active",  # 门店状态，固定 active，代表正常营业
                )
            )
            # 每生成一条门店数据，门店 id 加 1，为下一条门店准备主键
            store_id += 1
    # 调用游标的 executemany 批量插入，一次性把全部门店数据写入 stores 表
    cursor.executemany(
        # 插入门店表 stores，字段顺序必须和上面元组顺序一一对应
        "INSERT INTO stores (id, store_code, store_name, region, city, store_type, opened_at, "
        "area_sqm, employee_count, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        store_rows,  # 传入我们前面循环组装好的全部门店数据列表
    )

    # 调用之前写好的私有工具函数 _fetch_ids，从 stores 门店表查出所有门店主键 id
    # 返回的列表，后面分配员工所属门店的时候循环复用
    store_ids = _fetch_ids(cursor, "stores")
    # 定义空列表 employee_rows，在内存缓存所有员工待插入数据，攒完批量入库
    employee_rows = []
    # enumerate 遍历员工姓名池，CUSTOMER_NAMES 拼接 EMPLOYEE_EXTRA_NAMES 合并成一个大名字列表
    # start=1 让序号从 1 开始，这个序号直接作为员工主键 id
    for idx, name in enumerate(CUSTOMER_NAMES + EMPLOYEE_EXTRA_NAMES, start=1):
        # 使用取模运算循环复用岗位部门列表，避免下标越界
        # (idx - 1) 是为了从 0 下标开始匹配 EMPLOYEE_ROLES，取出岗位、部门
        job_title, department = EMPLOYEE_ROLES[(idx - 1) % len(EMPLOYEE_ROLES)]
        # 把一条员工数据打包成元组，追加到员工数据列表
        employee_rows.append(
            (
                idx,  # 员工主键 id，由循环序号控制
                f"EMP{idx:04d}",  # 员工编号，EMP 前缀 + 4 位补零序号
                name,  # 员工姓名，来自合并后的名字池
                "男" if idx % 2 else "女",  # 奇偶判断，交替分配性别
                job_title,  # 岗位名称，从员工角色池取出
                department,  # 所属部门，和岗位配套取出
                REGIONS[(idx - 1) % len(REGIONS)],  # 所属大区，取模循环复用大区列表
                store_ids[(idx - 1) % len(store_ids)],  # 所属门店 id，取模循环复用门店 id 列表
                today - timedelta(days=rng.randint(90, 2200)),  # 入职日期，基准日期往前随机推 90~2200 天
                f"139{rng.randint(10000000, 99999999):08d}",  # 手机号，固定 139 开头，后面拼接 8 位随机数字
                f"emp{idx:03d}@example.com",  # 员工邮箱，emp 加三位序号，统一域名
                float(rng.choice([6500, 8000, 9500, 12000, 15000, 18000])),  # 在预设薪资池随机选一个工资
                "active" if idx % 13 else "leave",  # 员工状态：每第 13 号员工标记为离职 leave，其余在职 active
            )
        )

    # 批量执行员工插入 SQL，一次性把全部员工数据写入 employees 表
    cursor.executemany(
        # 插入员工表，字段顺序必须和上面元组里面的数据顺序严格对齐
        "INSERT INTO employees (id, employee_no, name, gender, job_title, department, region, "
        "store_id, hire_date, phone, email, salary, status) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        employee_rows,  # 传入内存中提前组装好的全部员工数据列表
    )


# 定义私有函数，用来生成核心业务种子数据：客户、商品、订单、明细、退款、目标、库存
# cursor：数据库游标，用来执行 SQL；rng：独立随机对象，保证固定种子下结果可复现
# today：基准日期；months：提前生成好的连续月份字符串列表；返回 None，只写库不返回值
def _seed_core(cursor: Any, rng: random.Random, today: date, months: list[str]) -> None:
    """客户、商品、订单、明细、退款、目标、库存。"""
    # 取出月份列表最后一个是当前月份，倒数第二个是上个月，供后面订单、指标使用
    current_month, previous_month = months[-1], months[-2]
    # 定义空列表，用来缓存所有客户行数据，全部组装完成后批量插入
    customer_rows = []
    # 初始化字典，key 是大区名称，value 是这个大区下所有客户 id 的列表
    # 后面生成订单的时候，我们可以按大区挑选客户，保证业务分布合理
    customer_ids_by_region: dict[str, list[int]] = {region: [] for region in REGIONS}

    # 遍历客户姓名池，start=1 代表序号从 1 开始，序号直接作为客户主键 id
    for idx, name in enumerate(CUSTOMER_NAMES, start=1):
        # 使用取模循环复用大区列表，客户均匀分配到各个大区，避免下标越界
        region = REGIONS[(idx - 1) % len(REGIONS)]
        # 根据拿到的大区，取出这个大区对应的全部城市列表
        cities = REGION_CITIES[region]
        # 继续取模，在当前大区的城市列表里循环挑选城市
        city = cities[(idx - 1) % len(cities)]
        # 客户分层标签，取模循环复用客户分段池，比如高价值、潜力客户
        segment = SEGMENTS[(idx - 1) % len(SEGMENTS)]

        # 把一条客户数据打包成元组，追加到客户数据列表
        customer_rows.append(
            (
                idx,                                      # 客户主键 id，循环序号自增
                name,                                     # 客户姓名，来自 CUSTOMER_NAMES 池子
                f"138{rng.randint(10000000, 99999999):08d}", # 模拟手机号，固定 138 开头，后面 8 位随机数字
                f"user{idx:03d}@example.com",              # 客户邮箱，user 加三位序号，统一域名
                city,                                     # 客户所在城市
                region,                                   # 客户所属大区
                segment,                                  # 客户分层标签，用于客户分析
                today - timedelta(days=rng.randint(30, 720)), # 客户注册时间，基准日期往前随机 30～720 天
            )
        )
        # 把当前客户 id 追加进对应大区的客户 id 列表，维护大区客户分组
        customer_ids_by_region[region].append(idx)

    # 批量插入客户数据，一次性把内存里所有客户记录写入 customers 表
    cursor.executemany(
        # 插入客户表，字段顺序必须和上面元组顺序严格对齐
        "INSERT INTO customers (id, name, phone, email, city, region, segment, created_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        customer_rows,
    )

    # 使用列表推导式一次性组装全部商品数据行
    # 遍历 PRODUCTS 常量，start=1 把序号从 1 开始，直接作为商品主键 id
    product_rows = [
        (idx, name, category, float(unit_price), float(cost))
        for idx, (name, category, unit_price, cost) in enumerate(PRODUCTS, start=1)
    ]

    # 批量插入商品数据到 products 商品表
    # 字段顺序必须和上面元组内部顺序严格保持一致
    cursor.executemany(
        "INSERT INTO products (id, name, category, unit_price, cost) "
        "VALUES (%s, %s, %s, %s, %s)",
        product_rows,
    )

    # 定义空列表，用来存放订单主表待插入数据，全部组装完成后批量入库
    order_rows = []
    # 定义空列表，用来存放订单明细待插入数据
    item_rows = []
    # 定义空列表，用来存放退款记录待插入数据
    refund_rows = []
    # 订单编号起点，从 1001 开始，方便区分，不会和前面客户、商品 id 冲突
    order_id = 1001
    # 订单明细编号起点，明细单独自增
    item_id = 1
    # 退款记录编号起点，退款记录单独自增
    refund_id = 1
    # 构造订单状态池，通过数量配比控制各状态出现概率
    # 76 份 paid、9 份 pending、8 份 refunded、7 份 cancelled，用来模拟真实订单分布
    status_pool = ["paid"] * 76 + ["pending"] * 9 + ["refunded"] * 8 + ["cancelled"] * 7

    # 外层循环，依次遍历每一个月份，按月份生成订单
    for month in months:
        # 第二层循环，遍历所有大区，订单按大区分散生成
        for region in REGIONS:
            # 根据当前大区，取出这个大区对应的全部客户 id 列表
            region_customers = customer_ids_by_region[region]
            # 第三层循环，slot 只是循环序号，每个大区每个月生成 4 笔订单
            for slot in range(4):
                # 业务埋点标记：当月并且是华南大区，用来制造本月下滑场景
                is_decline_current = month == current_month and region == "华南"
                # 业务埋点标记：上月并且是华南大区，保证上月订单正常成交
                is_decline_previous = month == previous_month and region == "华南"

                # 在当前大区的客户里面随机挑选一个客户作为这笔订单的下单人
                customer_id = rng.choice(region_customers)

                # 如果是华南上月订单，强制状态为已付款，保证上月基数高
                if is_decline_previous:
                    status = "paid"
                # 如果是华南当月订单，用固定列表轮流分配状态，制造退款、取消变多
                elif is_decline_current:
                    status = ["refunded", "cancelled", "refunded", "paid"][slot]
                # 其他区域、其他月份，从预先配置好的状态池随机取订单状态
                else:
                    status = rng.choice(status_pool)

                # 随机生成日期中的日，范围 1～27，避免跨月问题
                day = rng.randint(1, 27)
                # 拼接成标准日期字符串，再转成 date 对象
                order_date = date.fromisoformat(f"{month}-{day:02d}")
                # 防止订单日期超过基准日期 today，超过就强制改成 today
                if order_date > today:
                    order_date = today

                # 从商品列表随机挑选 1～3 个商品，作为这笔订单的明细
                chosen_products = rng.sample(product_rows, k=rng.randint(1, 3))

                # 折扣率逻辑：华南埋点月份不打折，其余情况随机挑选折扣
                # 计算这笔订单的折扣率
                # 如果是华南上月或者华南当月这两个特殊埋点月份，折扣固定为 0，不打折
                # 其余情况从折扣列表随机挑选，列表里放两个 0.0，代表大部分订单无折扣
                discount_rate = (
                    0.0  # 满足条件：折扣率固定 0，无优惠
                    if (is_decline_previous or is_decline_current)  # 判断：是否为华南埋点月份
                    else rng.choice([0.0, 0.0, 0.02, 0.05, 0.08])  # 普通订单，随机选折扣比例
                )

                # 保存每条明细的商品、数量、单价、税前金额，用于后续分摊折扣
                line_specs: list[tuple[tuple[Any, ...], int, float, float]] = []
                # 订单商品合计总额，折扣前的毛金额
                gross_total = 0.0

                # 遍历这笔订单选中的每一个商品，计算明细原始金额
                for product in chosen_products:
                    # 华南上月订单数量拉高，用来垫高基数；其他情况数量 1～3
                    quantity = rng.randint(7, 12) if is_decline_previous else rng.randint(1, 3)
                    # 如果是华南当月，强制数量 1～2，配合退款场景压低成交
                    if is_decline_current:
                        quantity = rng.randint(1, 2)
                    # 取出商品单价，转成浮点数参与计算
                    unit_price = float(product[3])
                    # 计算该商品行原始金额，保留两位小数
                    gross = round(quantity * unit_price, 2)
                    # 累加到订单总毛金额
                    gross_total += gross
                    # 把这条商品明细信息存入列表，供后面分摊折扣使用
                    line_specs.append((product, quantity, unit_price, gross))

                # 整单折扣金额 = 毛总额 × 折扣率，保留两位小数
                discount = round(gross_total * discount_rate, 2)
                # 订单实际应收金额 = 毛总额减去折扣
                net_total = round(gross_total - discount, 2)

                # 用来记录已经分摊给明细的金额总和，最后一条做兜底，避免尾差
                allocated = 0.0

                # 循环明细，把订单实付金额分摊到每一条订单明细
                for index, (product, quantity, unit_price, gross) in enumerate(line_specs):
                    # 如果是最后一条明细，直接用剩余金额兜底，消除浮点计算尾差
                    if index == len(line_specs) - 1:
                        line_amount = round(net_total - allocated, 2)
                    # 非最后一条明细，按比例分摊折扣后的金额
                    else:
                        line_amount = round(gross * (1 - discount_rate), 2)
                        allocated += line_amount
                    # 组装明细记录，追加到明细列表，等待批量入库
                    item_rows.append(
                        (item_id, order_id, product[0], quantity, unit_price, line_amount)
                    )
                    # 明细主键自增，准备下一条明细
                    item_id += 1

                # 取第一个商品的分类作为这笔订单的主分类，用于报表按品类分析
                category = chosen_products[0][2]
                # 华南上月固定为直营；其余订单随机分配渠道
                channel = "直营" if is_decline_previous else rng.choice(CHANNELS)
                # 组装订单主记录，追加到订单列表，等待批量入库
                order_rows.append(
                    (
                        order_id,  # 订单主键
                        f"SO{order_id:06d}",  # 订单编号，SO 前缀 + 6 位数字
                        customer_id,  # 下单客户 id
                        region,  # 所属大区
                        category,  # 订单主品类
                        net_total,  # 折扣后实付金额
                        discount,  # 整单折扣金额
                        order_date,  # 订单日期
                        status,  # 订单状态
                        channel,  # 销售渠道
                    )
                )

                # 判断这笔订单状态，如果是已退款，才生成退款记录；其他状态不生成退款
                if status == "refunded":
                    # 退款金额，在订单实付金额的 30% 到全额之间随机，保留两位小数，符合金额规范
                    refund_amount = round(net_total * rng.uniform(0.3, 1.0), 2)
                    # 退款日期：订单日后 1～20 天随机，同时不能超过基准日期 today，防止出现未来日期脏数据
                    refund_day = min(order_date + timedelta(days=rng.randint(1, 20)), today)
                    # 组装退款记录，追加到退款列表，后面统一批量入库
                    refund_rows.append(
                        (refund_id, order_id, refund_day, refund_amount, rng.choice(REFUND_REASONS))
                    )
                    # 退款主键自增，保证下一条退款记录 id 唯一
                    refund_id += 1

                # 当前订单、明细、退款全部处理完成，订单 id 自增，准备下一笔订单
                order_id += 1

    # 所有订单在内存组装完毕，批量插入订单主表，减少数据库交互，提升速度
    cursor.executemany(
        "INSERT INTO orders (id, order_no, customer_id, region, category, amount, "
        "discount_amount, order_date, status, channel) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        order_rows,
    )
    # 批量插入订单明细表，一笔订单可以对应多条明细，是标准一对多结构
    cursor.executemany(
        "INSERT INTO order_items (id, order_id, product_id, quantity, unit_price, amount) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        item_rows,
    )
    # 批量插入退款表，只有状态为 refunded 的订单才会在这里产生数据
    cursor.executemany(
        "INSERT INTO refunds (id, order_id, refund_date, amount, reason) "
        "VALUES (%s, %s, %s, %s, %s)",
        refund_rows,
    )

    # 执行 SQL 查询，统计已付款订单，按大区、月份汇总实际销售金额
    cursor.execute(
        # 取出大区，把订单日期格式化为年-月，作为分组字段
        "SELECT region, DATE_FORMAT(order_date, '%Y-%m') AS month, "
        # 求和销售额，COALESCE 保证没有数据时返回 0，避免 null
        "COALESCE(SUM(amount), 0) AS sales_amount "
        # 只统计状态为 paid 已付款的有效订单，排除退款、取消、待支付
        "FROM orders WHERE status = 'paid' GROUP BY region, DATE_FORMAT(order_date, '%Y-%m')"
    )

    # 把查询结果转成字典，key 是 (大区,月份)，value 是对应实际销售额，方便后面快速取值
    actual = {
        (str(row["region"]), str(row["month"])): float(row["sales_amount"] or 0)
        for row in cursor.fetchall()
    }
    # 定义空列表，存放业绩目标表待插入数据，后续批量写入
    target_rows = []
    # 目标表主键起始值，从 1 开始自增
    target_id = 1
    # 目标浮动系数池，用来基于实际业绩上浮或者下调目标
    factors = [0.85, 0.95, 1.05, 1.15, 1.25]

    # 取最后 12 个月份循环生成目标，构造近一年的业绩目标数据
    for month_index, month in enumerate(months[-12:]):
        # 遍历所有大区，每个大区每个月都生成一条业绩目标
        for region_index, region in enumerate(REGIONS):
            # 从上面建好的实际销售字典取值，没有对应数据就返回 0
            actual_amount = actual.get((region, month), 0.0)
            # 计算目标金额，保底 50000；用系数乘以实际金额，再按百位取整
            target_amount = max(
                50000.0,
                round(actual_amount * factors[(month_index + region_index) % len(factors)], -2),
            )
            # 组装目标记录，追加进列表，等待批量入库
            target_rows.append((target_id, month, region, target_amount))
            # 目标主键自增，保证下一条记录 id 唯一
            target_id += 1

    # 批量插入全部业绩目标数据到 targets 表，一次性提交，减少数据库交互
    cursor.executemany(
        "INSERT INTO targets (id, month, region, target_amount) VALUES (%s, %s, %s, %s)",
        target_rows,
    )

    # 定义空列表，用来存放库存表待插入数据，后续统一批量入库
    inventory_rows = []
    # 库存表主键起始值，从 1 开始，循环中持续自增
    inventory_id = 1

    # 遍历所有商品，为每一个商品生成库存数据
    for product in product_rows:
        # 遍历所有大区，一个商品在每个大区都有一条独立库存记录
        for region_index, region in enumerate(REGIONS):
            # 使用取模规则标记低库存商品，制造部分缺货预警场景，供报表分析
            low_stock = product[0] % 6 == 0 or (product[0] + region_index) % 11 == 0
            # 判断是否命中低库存标记，分支设置库存数量和安全库存
            if low_stock:
                # 低库存分支：现有库存 0～12，模拟快要断货、部分缺货
                stock = rng.randint(0, 12)
                # 低库存分支安全库存设置偏高，更容易触发库存预警
                safety = rng.randint(30, 60)
            else:
                # 正常库存分支：现有库存充足，范围 35～180
                stock = rng.randint(35, 180)
                # 正常库存分支安全库存偏低，不会轻易预警
                safety = rng.randint(20, 50)
            # 组装一条库存记录，追加到库存列表等待批量写入
            inventory_rows.append(
                (inventory_id, product[0], region, stock, safety, today)
            )
            # 库存主键自增，保证下一条库存记录 id 唯一
            inventory_id += 1

    # 批量插入全部库存快照数据到 inventory 库存表，减少数据库交互
    cursor.executemany(
        "INSERT INTO inventory (id, product_id, region, stock_qty, safety_stock, snapshot_date) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        inventory_rows,
    )


# 定义私有函数，用来生成客户地址、客户跟进、商品供应商关系这一批辅助业务数据
def _seed_customer_profile(cursor: Any, rng: random.Random, today: date) -> None:
    """客户地址、客户跟进、商品供应商关系。"""
    # 查询客户表，拿到客户 id、城市、大区，按客户 id 排序
    cursor.execute("SELECT id, city, region FROM customers ORDER BY id")
    # 取出全部客户查询结果，后面循环生成地址要用
    customers = cursor.fetchall()
    # 列表推导式，单独提取所有客户 id，方便后续其他逻辑使用
    customer_ids = [int(row["id"]) for row in customers]
    # 调用封装好的函数，取出员工表全部主键 id，用于分配跟进员工
    employee_ids = _fetch_ids(cursor, "employees")
    # 调用封装好的函数，取出供应商表全部主键 id，后面绑定商品供应商
    supplier_ids = _fetch_ids(cursor, "suppliers")
    # 查询商品表，拿到商品 id 和售价，按商品 id 排序
    cursor.execute("SELECT id, unit_price FROM products ORDER BY id")
    # 取出全部商品查询结果，后面绑定供应商关系使用
    products = cursor.fetchall()

    # 定义空列表，存放客户地址待插入数据，最后批量入库
    address_rows = []
    # 地址表主键起始值，从 1 开始自增
    address_id = 1

    # 遍历每一条客户记录，给每个客户生成一条收货地址
    for idx, customer in enumerate(customers):
        # 取出客户所属城市，转为字符串，用于拼接详细地址
        city = str(customer["city"])
        # 组装一条客户地址记录，追加到地址列表
        address_rows.append(
            (
                address_id,                                 # 地址主键
                int(customer["id"]),                        # 关联客户 id
                "收货",                                     # 地址类型固定为收货地址
                str(customer["region"]),                    # 所属大区，和客户保持一致
                city,                                       # 所属城市，和客户保持一致
                DISTRICTS[idx % len(DISTRICTS)],            # 循环取区县名称，保证分布均匀
                f"{city}{ROADS[idx % len(ROADS)]}{rng.randint(1, 300)}号", # 拼接街道门牌号
                f"{rng.randint(100000, 999999)}",           # 随机生成 6 位邮编
                1,                                          # 标记是否为默认地址，1 代表默认
                today - timedelta(days=rng.randint(30, 700)),# 地址创建时间，往前随机 30～700 天
            )
        )
        # 地址主键自增，下一条地址使用新 id
        address_id += 1

    # 循环新增 20 条账单地址，用来模拟一个客户存在多条不同类型地址的场景
    for idx in range(20):
        # 用取模循环选取客户，客户数量不足 20 时自动复用已有客户
        customer = customers[idx % len(customers)]
        # 取出客户对应的城市，转为字符串，用于地址拼接
        city = str(customer["city"])
        # 组装账单地址记录，追加到地址列表，等待批量入库
        address_rows.append(
            (
                address_id,  # 地址主键
                int(customer["id"]),  # 关联客户编号
                "账单",  # 地址类型标记为账单地址
                str(customer["region"]),  # 所属大区，和客户保持一致
                city,  # 城市，沿用客户所在城市
                DISTRICTS[(idx + 3) % len(DISTRICTS)],  # 偏移取区县，和收货地址错开
                f"{city}{ROADS[(idx + 2) % len(ROADS)]}{rng.randint(1, 300)}号",  # 拼接详细街道门牌号
                f"{rng.randint(100000, 999999)}",  # 随机生成 6 位邮政编码
                0,  # 0 代表不是默认地址
                today - timedelta(days=rng.randint(10, 400)),  # 创建时间在过去 10～400 天内
            )
        )
        # 地址主键自增，保证下一条地址主键唯一
        address_id += 1

    # 批量写入全部地址数据到客户地址表，一次性提交，减少数据库交互
    cursor.executemany(
        "INSERT INTO customer_addresses (id, customer_id, address_type, province, city, district, "
        "detail_address, postal_code, is_default, created_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        address_rows,
    )

    # 定义空列表，存放客户跟进记录，后续统一批量入库
    followup_rows = []
    # 循环生成 200 条客户跟进记录，主键从 1 到 200
    for idx in range(1, 201):
        # 跟进日期随机在今天往前 0～360 天，模拟近一年的跟进记录
        followup_date = today - timedelta(days=rng.randint(0, 360))
        # 组装一条客户跟进记录，追加到列表
        followup_rows.append(
            (
                idx,  # 跟进记录主键
                rng.choice(customer_ids),  # 随机选一个被跟进客户
                rng.choice(employee_ids),  # 随机选一个负责跟进员工
                followup_date,  # 本次跟进发生日期
                rng.choice(FOLLOWUP_CHANNELS),  # 随机挑选跟进渠道
                rng.choice(FOLLOWUP_CONTENTS),  # 随机挑选跟进内容主题
                # 下次跟进时间，不超过今天
                min(followup_date + timedelta(days=rng.randint(7, 60)), today),
                rng.choice(FOLLOWUP_RESULTS),  # 随机挑选本次跟进结果
            )
        )

    # 批量插入全部客户跟进数据到客户跟进表，减少数据库交互
    cursor.executemany(
        "INSERT INTO customer_followups (id, customer_id, employee_id, followup_date, channel, "
        "content, next_followup_date, result) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        followup_rows,
    )

    # 定义空列表，存放商品供应商关联记录，后续批量入库
    product_supplier_rows = []
    # 这条关联记录的主键，从 1 开始自增
    row_id = 1
    # 用集合保存已经出现过的（商品id，供应商id），用来去重校验
    seen: set[tuple[int, int]] = set()

    # 遍历每一条商品，给商品分配对应的供应商
    for product in products:
        # 取出商品 id，转为整数，用于外键绑定
        product_id = int(product["id"])
        # 用取模算法稳定分配供应商，同一个商品永远绑定同一个供应商
        supplier_id = supplier_ids[(product_id - 1) % len(supplier_ids)]
        # 把商品和供应商的组合存入集合，标记已经存在
        seen.add((product_id, supplier_id))
        # 组装商品供应商关联记录，追加到列表
        product_supplier_rows.append(
            (
                row_id,  # 关联表主键
                product_id,  # 商品编号
                supplier_id,  # 供应商编号
                # 供货成本，在售价的 0.55～0.78 倍之间
                round(float(product["unit_price"]) * rng.uniform(0.55, 0.78), 2),
                rng.randint(3, 15),  # 最小起订数量
                1,  # 标记为有效启用状态
                today - timedelta(days=rng.randint(100, 1200)),  # 合作开始时间，往前随机 100～1200 天
            )
        )
        # 主键自增，准备下一条商品供应商记录
        row_id += 1

        # 判断商品id对3取模等于0，命中条件就给这个商品新增第二条供应商记录
        if product_id % 3 == 0:
            # 用偏移取模算出第二个供应商id，分配一个不一样的供应商
            second = supplier_ids[(product_id + 2) % len(supplier_ids)]
            # 判断这条商品+供应商组合不在集合里，防止重复绑定
            if (product_id, second) not in seen:
                # 把新的组合加入集合，标记已经存在
                seen.add((product_id, second))
                # 组装第二条供应商记录，追加到列表等待入库
                product_supplier_rows.append(
                    (
                        row_id,  # 关联表主键
                        product_id,  # 商品编号
                        second,  # 第二供应商编号
                        # 第二供应商供货成本区间，比主供应商略高
                        round(float(product["unit_price"]) * rng.uniform(0.58, 0.82), 2),
                        rng.randint(5, 20),  # 第二供应商最小起订量
                        0,  # 0代表不是主供应商，是备选供应商
                        # 合作起始时间，往前随机100～900天
                        today - timedelta(days=rng.randint(100, 900)),
                    )
                )
                # 主键自增，下一条记录使用新id
                row_id += 1

        # 批量插入全部商品供应商关联数据，一次性提交数据库
        cursor.executemany(
            "INSERT INTO product_suppliers (id, product_id, supplier_id, supply_price, "
            "lead_time_days, is_primary, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            product_supplier_rows,
        )


# 定义私有函数，用来生成支付流水、发货单、发货明细这一类履约相关数据
def _seed_fulfillment(cursor: Any, rng: random.Random, today: date) -> None:
    """支付流水、发货单、发货明细。"""
    # 查询订单表，取出我们需要的字段，按订单 id 排序
    cursor.execute(
        "SELECT id, customer_id, region, order_date, status, amount FROM orders ORDER BY id"
    )
    # 拿到全部订单结果，后面循环生成支付记录要用
    orders = cursor.fetchall()
    # 查询订单明细表，取出明细 id、订单 id、数量，按明细 id 排序
    cursor.execute("SELECT id, order_id, quantity FROM order_items ORDER BY id")
    # 定义字典，key 是订单 id，value 是这个订单下所有明细的列表
    items_by_order: dict[int, list[dict[str, Any]]] = {}
    # 遍历每一条明细，按订单 id 分组，把明细放进对应订单的列表里
    for item in cursor.fetchall():
        items_by_order.setdefault(int(item["order_id"]), []).append(item)
    # 查询仓库表，取出仓库 id 和所属大区，按仓库 id 排序
    cursor.execute("SELECT id, region FROM warehouses ORDER BY id")
    warehouses = cursor.fetchall()
    # 提取全部仓库 id，放到列表备用
    warehouse_ids = [int(row["id"]) for row in warehouses]
    # 构造大区到仓库 id 的映射，同一个大区直接匹配对应仓库
    region_warehouse = {str(row["region"]): int(row["id"]) for row in warehouses}

    # 建立订单状态到支付流水状态的映射关系，做状态转换
    payment_status = {"paid": "success", "refunded": "refunded", "pending": "failed"}
    # 定义空列表，存放支付流水记录，后续批量入库
    payment_rows = []
    # 支付流水主键起始值，从 1 开始自增
    payment_id = 1

    # 循环每一条订单，为符合条件的订单生成支付流水
    for order in orders:
        # 根据订单状态，拿到对应的支付状态
        status = payment_status.get(str(order["status"]))
        # 如果不在映射表里，跳过这条订单，不生成支付记录
        if not status:
            continue
        # 取出订单 id，转为整数，作为外键
        order_id = int(order["id"])
        # 从支付方式常量池随机选一种支付方式
        method = rng.choice(PAYMENT_METHODS)
        # 组装一条支付流水记录，追加到列表
        payment_rows.append(
            (
                payment_id,                                 # 支付流水主键
                f"PAY{order_id:06d}",                       # 支付单号，PAY 前缀 + 6 位订单编号
                order_id,                                   # 关联订单 id
                order["order_date"],                        # 支付日期直接复用订单日期
                method,                                     # 支付方式
                order["amount"],                            # 支付金额，和订单金额保持一致
                status,                                     # 支付状态
                f"{method[:2]}{rng.randint(10**12, 10**13 - 1)}", # 拼接交易流水号
            )
        )
        # 支付流水主键自增，准备下一条支付记录
        payment_id += 1

    # 批量插入全部支付流水数据到支付表，一次性提交数据库
    cursor.executemany(
        "INSERT INTO payments (id, payment_no, order_id, payment_date, method, amount, status, "
        "transaction_ref) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        payment_rows,
    )

    # 定义空列表，存放发货单主表数据，后续批量入库
    shipment_rows = []
    # 字典用来保存订单id和对应的发货单id，后面生成发货明细时快速查找
    shipment_by_order: dict[int, int] = {}
    # 发货单主键从 1 开始自增
    shipment_id = 1

    # 循环遍历每一条订单，符合条件才生成发货单
    for order in orders:
        # 取出订单状态，转成字符串方便判断
        order_status = str(order["status"])
        # 只有已付款、已退款的订单才生成发货单，其他状态跳过
        if order_status not in {"paid", "refunded"}:
            continue
        # 取出订单id，转为整数作为外键
        order_id = int(order["id"])
        # 发货日期：订单日后 0～2 天随机，同时不能超过今天，防止未来日期
        ship_date = min(order["order_date"] + timedelta(days=rng.randint(0, 2)), today)
        # 从承运商常量里随机选一家快递公司
        carrier = rng.choice(list(CARRIERS))
        # 分支判断发货单状态：退款订单标记为退回；正常订单多数已签收，少量在途中
        status = (
            "returned"
            if order_status == "refunded"
            else rng.choice(["delivered", "delivered", "delivered", "shipped"])
        )
        # 组装一条发货单记录，追加到列表
        shipment_rows.append(
            (
                shipment_id,  # 发货单主键
                f"SHP{order_id:06d}",  # 发货单号，SHP 前缀 +6 位订单编号
                order_id,  # 关联订单 id
                # 优先本区仓库，取不到就用第一个仓库兜底
                region_warehouse.get(str(order["region"]), warehouse_ids[0]),
                ship_date,  # 发货日期
                carrier,  # 承运商名称
                f"{CARRIERS[carrier]}{rng.randint(10 ** 9, 10 ** 10 - 1)}",  # 拼接物流单号
                status,  # 发货单状态
            )
        )
        # 把订单 id 和发货单 id 存入字典，给明细环节使用
        shipment_by_order[order_id] = shipment_id
        # 发货单主键自增，准备下一条发货单
        shipment_id += 1

    # 批量插入全部发货单数据到 shipments 表，减少数据库交互次数
    cursor.executemany(
        "INSERT INTO shipments (id, shipment_no, order_id, warehouse_id, ship_date, carrier, "
        "tracking_no, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        shipment_rows,
    )

    # 定义空列表，存放发货明细数据，后续统一批量入库
    shipment_item_rows = []
    # 发货明细主键起始值，从 1 开始自增
    row_id = 1
    # 遍历订单和发货单的映射关系，拿到订单id以及对应的发货单id
    for order_id, shipment_id in shipment_by_order.items():
        # 取出当前订单对应的全部订单明细，没有明细就返回空列表
        for item in items_by_order.get(order_id, []):
            # 组装一条发货明细记录，追加到列表
            shipment_item_rows.append(
                (row_id, shipment_id, int(item["id"]), int(item["quantity"]))
            )
            # 明细主键自增，准备下一条发货明细
            row_id += 1
    # 批量插入全部发货明细，一次性提交数据库，减少交互次数
    cursor.executemany(
        "INSERT INTO shipment_items (id, shipment_id, order_item_id, quantity) "
        "VALUES (%s, %s, %s, %s)",
        shipment_item_rows,
    )


# 定义私有函数，用来生成促销、优惠券、核销、商品评价、营销活动这一类营销板块数据
def _seed_marketing(cursor: Any, rng: random.Random, today: date, months: list[str]) -> None:
    """促销、优惠券、核销、商品评价、营销活动。"""
    # 批量插入促销主表数据，使用提前定义好的促销常量配置
    cursor.executemany(
        "INSERT INTO promotions (id, promotion_name, promotion_type, start_date, end_date, "
        "discount_rate, status) VALUES (%s, %s, %s, %s, %s, %s, %s)",
        # 循环促销配置，id 从 1 开始自增，把每一行配置解包入库
        [(idx, *row) for idx, row in enumerate(PROMOTION_MASTER, start=1)],
    )
    # 定义列表，存放优惠券字典，后续用来组装插入语句
    coupons = []
    # 循环生成 30 张优惠券，主键从 1 到 30
    for idx in range(1, 31):
        # 利用月份列表循环选取起始月份，当月一号作为优惠券开始时间
        start = date.fromisoformat(months[(idx * 2) % len(months)] + "-01")
        # 有效期从起始日往后随机 60～150 天，得到优惠券结束日期
        end = start + timedelta(days=rng.randint(60, 150))
        # 判断结束日期早于今天，标记为已过期
        if end < today:
            status = "expired"
        # 序号是 11 的倍数，标记为手动禁用
        elif idx % 11 == 0:
            status = "disabled"
        # 其余情况标记为有效可用
        else:
            status = "active"
        # 序号对 3 取模等于 0 是百分比折扣，其余是固定金额折扣
        discount_type = "percent" if idx % 3 == 0 else "fixed"
        # 组装单条优惠券字典，保存所有字段
        # 组装单条优惠券字典，保存优惠券全部业务字段，追加到优惠券列表
        coupons.append(
            {
                "id": idx,  # 优惠券主键，循环下标直接作为id
                # 优惠券编码，CPN前缀，拼接年份标识和4位序号，方便识别
                "code": f"CPN{2025 + idx % 2}{idx:04d}",
                # 用取模循环取用预定义优惠券名称，循环复用名称常量
                "name": COUPON_NAMES[(idx - 1) % len(COUPON_NAMES)],
                "discount_type": discount_type,  # 折扣类型，分为百分比折扣、固定金额直减两种
                "discount_value": float(  # 折扣数值，根据折扣类型分开随机取值
                    rng.choice([5, 8, 10, 12, 15])  # 百分比折扣，从比例列表随机选
                    if discount_type == "percent"
                    else rng.choice([30, 50, 100, 150, 200])  # 固定金额券，从金额列表随机选
                ),
                # 使用门槛，订单要达到这个最低金额才可以用券
                "min_amount": float(rng.choice([199, 299, 499, 999, 1999])),
                "start": start,  # 优惠券生效起始日期
                "end": end,  # 优惠券失效截止日期
                "total_qty": rng.randint(500, 5000),  # 优惠券总发放数量，代表一共放出多少张
                "used_qty": 0,  # 初始化已使用数量为0，后续核销逻辑再更新这个值
                "status": status,  # 优惠券状态：有效、过期、禁用，用于营销报表筛选
            }
        )

        # 执行SQL查询，筛选可以用来核销优惠券的订单，只保留已付款、已退款的订单
        cursor.execute(
            "SELECT id, customer_id, order_date, amount FROM orders "
            "WHERE status IN ('paid', 'refunded') ORDER BY id"
        )
        # 取出查询结果，保存到变量，后面循环做优惠券核销的时候使用
        usable_orders = cursor.fetchall()

    # 定义空列表，存放优惠券核销记录，后续批量入库
    usage_rows = []
    # 定义计数器，用来统计每张优惠券被核销多少次
    used_counts: Counter[int] = Counter()
    # 循环生成一共 120 条优惠券核销记录，主键从 1 到 120
    for idx in range(1, 121):
        # 从符合条件的订单里随机挑选一条订单作为核销订单
        order = rng.choice(usable_orders)
        # 从优惠券列表里随机挑选一张优惠券
        coupon = coupons[rng.randrange(len(coupons))]
        # 取出订单金额，转为浮点型，用于计算优惠金额
        amount = float(order["amount"])
        # 判断优惠券类型，如果是百分比折扣，按比例计算优惠
        if coupon["discount_type"] == "percent":
            # 订单金额乘以折扣比例除以 100，保留两位小数
            discount = round(amount * coupon["discount_value"] / 100, 2)
        # 否则就是固定金额券，增加上限保护
        else:
            # 取固定优惠值和订单金额一半两者较小值，防止优惠大于订单一半
            discount = min(round(coupon["discount_value"], 2), round(amount * 0.5, 2))

        # 组合日期和随机时间，构造券的核销时间
        used_at = datetime.combine(
            order["order_date"],  # 核销日期沿用订单日期
            time(rng.randint(8, 21), rng.randint(0, 59))  # 随机生成 8 点到 21 点之间的时分
        )
        # 对应优惠券的核销计数加一，用来更新券的已使用数量
        used_counts[coupon["id"]] += 1
        # 组装一条核销记录，追加到核销列表
        usage_rows.append(
            (
                idx,  # 核销记录主键
                coupon["id"],  # 被使用的优惠券 id
                int(order["id"]),  # 使用优惠券的订单 id
                int(order["customer_id"]),  # 使用优惠券的客户 id
                used_at,  # 核销发生时间
                max(discount, 0.01),  # 优惠金额，保证至少大于 0
            )
        )

    # 定义空列表，存放优惠券更新后的入库数据，用于更新优惠券表已使用数量
    coupon_rows = []

    # 遍历全部优惠券，把统计出来的核销次数回填到优惠券的已使用数量字段
    for coupon in coupons:
        # 从计数器取出这张券的核销次数，赋值给 used_qty
        coupon["used_qty"] = used_counts[coupon["id"]]
        # 组装单条优惠券入库元组，追加到 coupon_rows
        coupon_rows.append(
            (
                coupon["id"],  # 优惠券主键
                coupon["code"],  # 优惠券编码
                coupon["name"],  # 优惠券名称
                coupon["discount_type"],  # 折扣类型：百分比 / 固定金额
                coupon["discount_value"],  # 折扣值
                coupon["min_amount"],  # 使用门槛最低金额
                coupon["start"],  # 生效开始日期
                coupon["end"],  # 失效结束日期
                coupon["total_qty"],  # 发放总数量
                coupon["used_qty"],  # 回填后的已核销数量
                coupon["status"],  # 优惠券状态
            )
        )

    # 批量插入优惠券主表全部数据
    cursor.executemany(
        "INSERT INTO coupons (id, coupon_code, coupon_name, discount_type, discount_value, "
        "min_amount, start_date, end_date, total_qty, used_qty, status) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        coupon_rows,
    )
    # 批量插入优惠券核销记录表，保存每一次用券明细
    cursor.executemany(
        "INSERT INTO coupon_usages (id, coupon_id, order_id, customer_id, used_at, "
        "discount_amount) VALUES (%s, %s, %s, %s, %s, %s)",
        usage_rows,
    )
    # 查询状态为已付款的订单，用来后续生成商品评价
    cursor.execute(
        "SELECT id, customer_id, order_date FROM orders WHERE status = 'paid' ORDER BY id"
    )

    # 取出刚刚查询出来的全部已付款订单，用来生成商品评价
    paid_orders = cursor.fetchall()
    # 调用工具函数，拿到所有商品id列表，后续随机选商品做评价
    product_ids = _fetch_ids(cursor, "products")
    # 定义空列表，存放商品评价记录，后续批量入库
    review_rows = []
    # 循环生成 300 条商品评价，主键从 1 到 300
    for idx in range(1, 301):
        # 从已付款订单中随机挑选一条订单，作为评价对应的订单
        order = rng.choice(paid_orders)
        # 加权随机打分，高分多、低分少，模拟真实电商评价分布
        rating = rng.choices([5, 4, 3, 2, 1], weights=[45, 30, 12, 8, 5], k=1)[0]
        # 评价时间在订单日后 1～30 天，同时不能超过今天
        review_date = min(order["order_date"] + timedelta(days=rng.randint(1, 30)), today)
        # 组装一条评价记录，追加到评价列表
        review_rows.append(
            (
                idx,  # 评价记录主键
                rng.choice(product_ids),  # 随机挑选被评价商品
                int(order["customer_id"]),  # 评价客户 id
                int(order["id"]),  # 对应的订单 id
                rating,  # 星级评分 1～5
                review_date,  # 评价提交日期
                rng.choice(REVIEW_CONTENTS[rating]),  # 根据评分匹配对应的评价文案
                "positive" if rating >= 4  # 4、5 星为正面
                else ("neutral" if rating == 3 else "negative"),  # 3 星中性，1、2 星负面
            )
        )
    # 批量插入商品评价数据到评价表
    cursor.executemany(
        "INSERT INTO product_reviews (id, product_id, customer_id, order_id, rating, "
        "review_date, content, sentiment) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        review_rows,
    )
    # 批量插入营销活动主表，使用提前定义好的营销活动常量配置
    cursor.executemany(
        "INSERT INTO marketing_campaigns (id, campaign_name, channel, start_date, end_date, "
        "budget, actual_cost, target_orders, actual_orders, status) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        # 循环营销配置，id 从 1 开始自增，解包每一行配置入库
        [(idx, *row) for idx, row in enumerate(MARKETING_CAMPAIGN_MASTER, start=1)],
    )


# 定义私有函数，用来生成供应链相关数据：库存流水、采购单、调拨单
def _seed_supply_chain(cursor: Any, rng: random.Random, today: date, months: list[str]) -> None:
    """库存流水、采购单、调拨单。"""

    # 查询商品表，取出商品id和成本，按商品id排序
    cursor.execute("SELECT id, cost FROM products ORDER BY id")
    # 拿到全部商品查询结果
    products = cursor.fetchall()
    # 提取所有商品id，存入列表备用
    product_ids = [int(row["id"]) for row in products]
    # 调用工具函数，取出全部仓库id列表
    warehouse_ids = _fetch_ids(cursor, "warehouses")
    # 调用工具函数，取出全部供应商id列表
    supplier_ids = _fetch_ids(cursor, "suppliers")

    # 库存变动类型配置，每一项含义：(变动类型名称, 随机权重, 数量符号规则)
    movement_types = [
        ("inbound", 30, 1),        # 采购入库，权重30，符号+1，库存增加
        ("outbound", 38, -1),      # 销售出库，权重38，符号-1，库存减少
        ("sale_return", 10, 1),    # 销售退货入库，权重10，符号+1，库存增加
        ("transfer_in", 8, 1),     # 仓库调入，权重8，符号+1，库存增加
        ("transfer_out", 8, -1),   # 仓库调出，权重8，符号-1，库存减少
        ("adjust", 6, 0),          # 库存盘点调整，权重6，符号0，数量可正可负
    ]
    # 定义空列表，存放库存流水记录，后续批量入库
    movement_rows = []
    # 开启循环，一共生成600条库存流水记录，主键从1开始，一直到600
    for idx in range(1, 601):
        # 取出全部变动类型名称，作为候选列表
        # 取出全部配置好的权重，用来控制各类库存变动被选中的概率
        # k=1 代表本次只随机选出1个结果
        movement_type = rng.choices(
            [item[0] for item in movement_types],
            weights=[item[1] for item in movement_types],
            k=1,
        )[0]
        # 遍历 movement_types 列表，找到和刚才选中类型一致的那一条
        # 取出它第三个值，也就是符号标记，用来控制库存增减逻辑
        sign = next(item[2] for item in movement_types if item[0] == movement_type)
        # 先生成基础数量，默认范围是1到120，都是正数
        quantity = rng.randint(1, 120)

        # 判断符号等于0，代表这条是库存盘点调整单
        if sign == 0:
            # 盘点调整比较特殊，可以盘盈、也可以盘亏，数量在-20到20之间
            quantity = rng.randint(-20, 20)
        # 判断符号小于0，代表出库类业务，库存要减少
        elif sign < 0:
            # 把正数取反，得到负数，入库之后库存就扣减
            quantity = -quantity

        # 定义字典，建立库存变动类型和单据前缀的映射关系
        # 不同业务对应不同单据编号前缀，方便后续识别、统计
        prefix = {
            "inbound": "PO",  # 采购入库，PO 代表采购订单
            "outbound": "SO",  # 销售出库，SO 代表销售订单
            "sale_return": "RT",  # 销售退货，RT 代表退货单
            "transfer_in": "TR",  # 仓库调入，TR 代表调拨单
            "transfer_out": "TR",  # 仓库调出，同样属于调拨单，前缀统一TR
            "adjust": "ADJ",  # 库存调整单，ADJ 代表盘点调整
        }[movement_type]

        # 组装一条库存流水记录，追加到库存流水列表 movement_rows
        movement_rows.append(
            (
                idx,  # 库存流水主键，循环变量作为唯一编号
                rng.choice(product_ids),  # 随机选一个商品id，代表发生变动的商品
                rng.choice(warehouse_ids),  # 随机选一个仓库id，代表发生变动的仓库
                movement_type,  # 库存变动类型，入库、出库、退货、调拨、调整等
                quantity,  # 变动数量，正数增加库存，负数减少库存
                today - timedelta(days=rng.randint(0, 540)),  # 流水日期，从今天往前随机0到540天
                f"{prefix}{rng.randint(100000, 999999)}",  # 拼接单据编号，前缀加上6位随机数字
            )
        )
        # 批量执行插入，一次性把全部库存流水写入数据库
        cursor.executemany(
            "INSERT INTO inventory_movements (id, product_id, warehouse_id, movement_type, "
            "quantity, movement_date, reference_no) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            movement_rows,
        )

    # 定义列表，用来存放采购单主表的数据行
    po_rows = []
    # 定义列表，用来存放采购单明细的数据行
    po_item_rows = []
    # 采购明细主键从 1 开始，后续每一条明细自增
    po_item_id = 1
    # 循环生成采购单主表，一共生成 30 张采购单，采购单id从 1 到 30
    for po_id in range(1, 31):
        # 从月份列表随机挑选一个月份，再随机生成当月 1 到 27 号的日期字符串
        order_date = date.fromisoformat(
            months[rng.randint(0, len(months) - 1)] + f"-{rng.randint(1, 27):02d}"
        )
        # 做日期保护，如果生成的日期超过今天，就改成今天，避免未来日期
        order_date = min(order_date, today)
        # 带权重随机选择采购单状态，一共四种状态可选
        status = rng.choices(
            # 候选状态列表：已收货、已审批、待审批、已取消
            ["received", "approved", "pending", "cancelled"],
            weights=[60, 20, 15, 5],  # 对应权重 60、20、15、5，已收货占比最高
            k=1,  # 每次只抽取一个结果
        )[0]  # 抽出的是单元素列表，用下标 0 取出状态字符串

        # 根据采购下单日期，往后推 7 到 21 天，得到预计到货日期
        expected_date = order_date + timedelta(days=rng.randint(7, 21))

        # 先把实际到货日期初始化为空，代表还没有收货
        received_date = None
        # 判断采购单状态是已收货，才去生成实际收货日期
        if status == "received":
            # 在预计到货日期基础上，提前 2 天或者延后 5 天，同时不能超过今天
            received_date = min(expected_date + timedelta(days=rng.randint(-2, 5)), today)

        # 从全部商品里面随机抽取 1 到 4 个商品，作为这张采购单的商品明细
        sample = rng.sample(products, k=rng.randint(1, 4))
        # 采购单总金额先初始化为 0，后面循环明细累加金额
        total_amount = 0.0

        # 遍历刚才抽中的商品，每个商品生成一条采购明细
        for product in sample:
            # 随机生成采购数量，每样商品采购 20 到 200 件
            quantity = rng.randint(20, 200)
            # 在商品成本价基础上上下浮动，模拟真实采购单价，保留两位小数
            unit_cost = round(float(product["cost"]) * rng.uniform(0.85, 1.05), 2)
            # 采购数量乘以采购单价，算出这条明细的金额
            amount = round(quantity * unit_cost, 2)
            # 把这条明细的金额累加到采购单总金额上
            total_amount += amount
            # 组装一条采购明细，追加到采购明细列表
            po_item_rows.append(
                # 明细字段依次是：明细主键、采购单id、商品id、数量、单价、金额
                (po_item_id, po_id, int(product["id"]), quantity, unit_cost, amount)
            )
            # 采购明细主键自增一，下一条明细用下一个编号
            po_item_id += 1
        # 明细都生成完，组装采购单主表这一行，追加到主表列表
        po_rows.append(
            (
                po_id,  # 采购单主键，就是循环变量
                f"PO{order_date:%Y%m}{po_id:04d}",  # 采购单号：PO+下单年月+四位流水号
                rng.choice(supplier_ids),  # 随机选一个供应商
                rng.choice(warehouse_ids),  # 随机选一个收货仓库
                order_date,  # 采购下单日期
                expected_date,  # 预计到货日期
                received_date,  # 实际到货日期，还没收货就是空
                status,  # 采购单状态
                round(total_amount, 2),  # 采购单总金额，保留两位小数
            )
        )
    # 批量插入采购单主表，一次把所有采购单写进数据库
    cursor.executemany(
        "INSERT INTO purchase_orders (id, po_no, supplier_id, warehouse_id, order_date, "
        "expected_date, received_date, status, total_amount) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
        po_rows,
    )
    # 批量插入采购单明细表，主表和明细通过采购单id关联起来
    cursor.executemany(
        "INSERT INTO purchase_order_items (id, purchase_order_id, product_id, quantity, "
        "unit_cost, amount) VALUES (%s, %s, %s, %s, %s, %s)",
        po_item_rows,
    )

    # 定义空列表，用来存放调拨单主表的数据行
    transfer_rows = []
    # 定义空列表，用来存放调拨单明细的数据行
    transfer_item_rows = []
    # 调拨明细主键从 1 开始，后面每生成一条明细就自增一
    transfer_item_id = 1
    # 循环生成 20 张调拨单，调拨单id从 1 到 20
    for transfer_id in range(1, 21):
        # 从全部仓库里随机抽两个不同的仓库，分别作为调出仓和调入仓
        from_id, to_id = rng.sample(warehouse_ids, k=2)
        # 调拨日期从今天往前随机 0 到 400 天
        transfer_date = today - timedelta(days=rng.randint(0, 400))
        # 带权重随机选择调拨单状态
        status = rng.choices(
            # 候选状态：已完成、在途中、待处理、已取消
            ["completed", "in_transit", "pending", "cancelled"],
            weights=[70, 12, 13, 5],  # 对应权重 70、12、13、5，已完成占比最高
            k=1,  # 每次只抽取一个结果
        )[0]  # 抽出单元素列表，用下标 0 取出状态字符串
        # 随机抽 1 到 3 个商品，作为这张调拨单的明细商品
        sample = rng.sample(products, k=rng.randint(1, 3))
        # 调拨总数量先初始化为 0，后面循环明细累加
        total_qty = 0
        # 遍历抽中的商品，每个商品生成一条调拨明细
        for product in sample:
            # 随机生成调拨数量，每样商品 5 到 60 件
            quantity = rng.randint(5, 60)
            # 把这条明细的数量累加到调拨总数量
            total_qty += quantity
            # 组装一条调拨明细，追加到调拨明细列表
            transfer_item_rows.append(
                # 明细字段：明细主键、调拨单id、商品id、调拨数量
                (transfer_item_id, transfer_id, int(product["id"]), quantity)
            )
            # 调拨明细主键自增一
            transfer_item_id += 1
        # 组装调拨单主表这一行，追加到主表列表
        transfer_rows.append(
            (
                transfer_id,  # 调拨单主键
                f"TR{transfer_date:%Y%m}{transfer_id:04d}",  # 调拨单号：TR+调拨年月+四位流水号
                from_id,  # 调出仓库id
                to_id,  # 调入仓库id
                transfer_date,  # 调拨日期
                status,  # 调拨单状态
                total_qty,  # 调拨总数量
            )
        )
    # 批量插入调拨单主表
    cursor.executemany(
        "INSERT INTO stock_transfers (id, transfer_no, from_warehouse_id, to_warehouse_id, "
        "transfer_date, status, total_qty) VALUES (%s, %s, %s, %s, %s, %s, %s)",
        transfer_rows,
    )
    # 批量插入调拨单明细表，主表和明细通过调拨单id关联
    cursor.executemany(
        "INSERT INTO stock_transfer_items (id, transfer_id, product_id, quantity) "
        "VALUES (%s, %s, %s, %s)",
        transfer_item_rows,
    )


# 定义私有函数，生成财务和服务数据：发票、费用报销、客服工单、工单回复、部门预算
def _seed_finance_service(
    cursor: Any, rng: random.Random, today: date, months: list[str]
) -> None:
    """发票、费用报销、客服工单、工单回复、部门预算。"""
    # 查询所有已付款订单，开发票要以已付款订单为依据
    cursor.execute(
        "SELECT id, customer_id, order_date, amount FROM orders "
        "WHERE status = 'paid' ORDER BY id"
    )
    # fetchall 取出全部已付款订单，保存下来给发票循环使用
    paid_orders = cursor.fetchall()
    # 查询全部员工的id和部门，费用报销要挂到员工和部门上
    cursor.execute("SELECT id, department FROM employees ORDER BY id")
    # 取出员工查询结果
    employees = cursor.fetchall()
    # 把员工id提取成整数列表，方便后面随机抽取员工
    employee_ids = [int(row["id"]) for row in employees]

    # 定义发票类型候选列表，三种类型后面轮流使用
    invoice_types = ["增值税普通发票", "增值税专用发票", "电子发票"]
    # 定义空列表，用来存放发票数据行
    invoice_rows = []
    # 遍历每一张已付款订单，enumerate 从 1 开始编号，这个编号就是发票主键
    for idx, order in enumerate(paid_orders, start=1):
        # 开票日期是订单日期往后 1 到 5 天，同时不能超过今天
        issue_date = min(order["order_date"] + timedelta(days=rng.randint(1, 5)), today)
        # 取出订单金额并转成浮点数，作为发票金额
        amount = float(order["amount"])
        # 组装一张发票记录，追加到发票列表
        invoice_rows.append(
            (
                idx,  # 发票主键，就是订单的序号
                f"INV{int(order['id']):08d}",  # 发票号：INV 加 8 位订单id
                int(order["id"]),  # 关联的订单id
                int(order["customer_id"]),  # 开票的客户id
                invoice_types[(idx - 1) % len(invoice_types)],  # 按序号轮流取发票类型，三种类型均匀分布
                issue_date,  # 开票日期
                amount,  # 发票金额
                13.00,  # 税率固定 13%，这是增值税税率
                round(amount * 13 / 113, 2),  # 价税分离，从含税金额里倒算税额
                "void" if idx % 37 == 0 else "issued",  # 每 37 张作废一张，其余正常开具
            )
        )
    # 批量插入发票表，一次性把全部发票写入数据库
    cursor.executemany(
        "INSERT INTO invoices (id, invoice_no, order_id, customer_id, invoice_type, "
        "issue_date, amount, tax_rate, tax_amount, status) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        invoice_rows,
    )

    # 定义空列表，用来存放费用报销数据行
    expense_rows = []
    # 循环生成 200 条费用报销记录，主键从 1 到 200
    for idx in range(1, 201):
        # 随机挑一个员工，报销要挂在具体员工名下
        employee = rng.choice(employees)
        # 报销日期从今天往前随机 0 到 540 天
        expense_date = today - timedelta(days=rng.randint(0, 540))
        # 组装一条费用报销记录，追加到报销列表
        expense_rows.append(
            (
                idx,  # 报销记录主键
                f"EXP{expense_date:%Y%m}{idx:05d}",  # 报销单号：EXP+报销年月+五位流水号
                int(employee["id"]),  # 报销员工的id
                str(employee["department"]),  # 员工所属部门
                rng.choice(EXPENSE_TYPES),  # 随机选费用类型：差旅、招待、办公等
                expense_date,  # 报销发生日期
                round(rng.uniform(200, 20000), 2),  # 报销金额 200 到 2 万之间，保留两位小数
                # 带权重随机生成报销状态
                rng.choices(
                    # 候选状态：已支付、已审批、草稿、已驳回
                    ["paid", "approved", "draft", "rejected"],
                    weights=[60, 25, 10, 5],  # 对应权重，已支付占比最高
                    k=1,  # 每次只抽一个
                )[0],  # 取下标 0 拿到状态字符串
                f"{rng.choice(EXPENSE_TYPES)}费用报销",  # 用费用类型拼出报销说明，比如差旅费用报销
            )
        )
    # 批量插入费用报销表，200 条报销一次性写完
    cursor.executemany(
        "INSERT INTO expenses (id, expense_no, employee_id, department, expense_type, "
        "expense_date, amount, status, description) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
        expense_rows,
    )

    # 查询所有订单的id和客户id，后面做客服工单要按客户找订单
    cursor.execute("SELECT id, customer_id FROM orders ORDER BY id")
    # 定义字典，键是客户id，值是这个客户名下的订单列表
    orders_by_customer: dict[int, list[dict[str, Any]]] = {}
    # 遍历查询出来的全部订单
    for order in cursor.fetchall():
        # 按客户id分组，客户第一次出现先建空列表，再把订单放进去
        orders_by_customer.setdefault(int(order["customer_id"]), []).append(order)

    # 调用工具函数，拿到全部客户id列表
    customer_ids = _fetch_ids(cursor, "customers")
    # 定义空列表，用来存放客服工单数据行
    ticket_rows = []
    # 定义辅助列表，记录每张工单的id和创建时间，后面生成回复要用
    ticket_meta = []
    # 循环生成 100 张客服工单，主键从 1 到 100
    for idx in range(1, 101):
        # 随机选一个客户，作为这张工单的发起客户
        customer_id = rng.choice(customer_ids)
        # 拼出工单创建时间：先随机日期，再随机时分
        created_at = datetime.combine(
            # 创建日期从今天往前随机 0 到 360 天
            today - timedelta(days=rng.randint(0, 360)),
            # 再随机生成 8 点到 21 点之间的时和分
            time(rng.randint(8, 21), rng.randint(0, 59)),
        )
        # 从分组字典里取这个客户的订单，没有订单就用空列表兜底
        related_orders = orders_by_customer.get(customer_id) or []
        # 决定工单要不要关联订单：70% 概率关联，30% 概率不关联
        order_id = (
            # 有订单的情况，随机抽一条订单，取出它的id
            int(rng.choice(related_orders)["id"])
            # 条件是客户名下有订单，并且随机数小于 0.7
            if related_orders and rng.random() < 0.7
            # 否则不关联订单，存空值
            else None
        )
        # 带权重随机生成工单状态
        status = rng.choices(
            # 候选状态：已关闭、已解决、处理中、待处理
            ["closed", "resolved", "processing", "open"],
            weights=[45, 25, 20, 10],  # 对应权重，已关闭占比最高
            k=1,  # 每次只抽一个状态
        )[0]  # 取下标 0 拿到状态字符串
        # 关闭时间先初始化为空，只有已关闭、已解决才需要填
        closed_at = None
        # 判断状态是已关闭或已解决，就生成关闭时间
        if status in {"closed", "resolved"}:
            # 关闭时间在创建时间之后 2 到 120 小时
            closed_at = created_at + timedelta(hours=rng.randint(2, 120))
            # 做时间保护：关闭时间不能超过当前时刻
            if closed_at > datetime.now():
                # 如果超了，就直接改成当前时间
                closed_at = datetime.now()
        # 组装一张工单记录，追加到工单列表
        ticket_rows.append(
            (
                idx,  # 工单主键
                f"TK{created_at:%Y%m%d}{idx:04d}",  # 工单号：TK+创建日期+四位流水号
                customer_id,  # 发起工单的客户id
                order_id,  # 关联的订单id，可能为空
                rng.choice(employee_ids),  # 随机分配一个处理员工
                created_at,  # 工单创建时间
                rng.choice(TICKET_CATEGORIES),  # 随机选工单分类：物流、售后、咨询等
                # 按 40、45、15 的权重随机生成优先级：低、中、高
                rng.choices(["low", "medium", "high"], weights=[40, 45, 15], k=1)[0],
                status,  # 工单状态
                rng.choice(TICKET_SUBJECTS),  # 从工单标题池里随机选一个标题
                closed_at,  # 工单关闭时间，未闭环为空
            )
        )
        # 把工单id和创建时间记到辅助列表，后面生成回复要用
        ticket_meta.append({"id": idx, "created_at": created_at})
    # 批量插入客服工单表，100 张工单一次性写完
    cursor.executemany(
        "INSERT INTO tickets (id, ticket_no, customer_id, order_id, employee_id, created_at, "
        "category, priority, status, subject, closed_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        ticket_rows,
    )

    # 定义空列表，用来存放工单回复数据行
    reply_rows = []
    # 回复主键从 1 开始，每生成一条回复就自增一
    reply_id = 1
    # 遍历刚才记录的每一张工单，给工单生成回复
    for ticket in ticket_meta:
        # 回复时间从工单创建时间开始往后推
        reply_at = ticket["created_at"]
        # 每张工单随机生成 0 到 4 条回复，可能一条都没有
        for _ in range(rng.randint(0, 4)):
            # 每条回复在前一条基础上往后推 1 到 36 小时
            reply_at = reply_at + timedelta(hours=rng.randint(1, 36))
            # 判断回复时间是不是超过了当前时刻
            if reply_at > datetime.now():
                # 如果超过了就停止，后面的回复不再生成
                break
            # 40% 概率是客户回复，60% 概率是员工回复
            is_customer = 1 if rng.random() < 0.4 else 0
            # 组装一条回复记录，追加到回复列表
            reply_rows.append(
                (
                    reply_id,  # 回复主键
                    ticket["id"],  # 所属工单id
                    # 客户回复时员工id为空，员工回复时随机选员工
                    None if is_customer else rng.choice(employee_ids),
                    reply_at,  # 回复时间
                    rng.choice(TICKET_REPLY_CONTENTS),  # 从回复话术池随机选一条内容
                    is_customer,  # 是否客户回复，1 是客户、0 是员工
                )
            )
            # 回复主键自增一
            reply_id += 1
    # 批量插入工单回复表，保存所有工单的回复记录
    cursor.executemany(
        "INSERT INTO ticket_replies (id, ticket_id, employee_id, reply_at, content, "
        "is_customer) VALUES (%s, %s, %s, %s, %s, %s)",
        reply_rows,
    )

    # 定义空列表，用来存放部门预算数据行
    budget_rows = []
    # 预算主键从 1 开始，每生成一条预算就自增一
    budget_id = 1
    # 第一层循环遍历预算部门：销售部、市场部、客服部等
    for department in BUDGET_DEPARTMENTS:
        # 第二层循环遍历大区：华北、华南、华东、华中、西南
        for region in REGIONS:
            # 第三层循环取最近 12 个月，每个月生成一条预算
            for month in months[-12:]:
                # 随机生成预算金额，8 万到 40 万之间，保留两位小数
                budget_amount = round(rng.uniform(80000, 400000), 2)
                # 组装一条预算记录，追加到预算列表
                budget_rows.append(
                    (
                        budget_id,  # 预算主键
                        department,  # 部门名称
                        region,  # 大区名称
                        month,  # 预算月份，格式 YYYY-MM
                        budget_amount,  # 预算金额
                        # 实际金额在预算上下浮动，模拟超支或者结余
                        round(budget_amount * rng.uniform(0.70, 1.25), 2),
                    )
                )
                # 预算主键自增一
                budget_id += 1
    # 批量插入部门预算表，部门和区域交叉、每月一条的预算就写完了
    cursor.executemany(
        "INSERT INTO budgets (id, department, region, month, budget_amount, actual_amount) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        budget_rows,
    )


# 定义对外入口函数 seed_database，传入数据库连接，负责整个种子数据的调度
def seed_database(conn: Any) -> None:
    """仅在所有业务表为空时写入演示数据，保证初始化从一个干净库开始。"""
    # 用 with 打开一个数据库游标，离开代码块会自动关闭游标
    with conn.cursor() as cursor:
        # 先检查数据库是不是空的，只要有一张业务表有数据就跳过初始化
        if not _is_empty_database(cursor):
            # 打印日志，提示数据库已有业务数据，跳过示例数据初始化
            LOGGER.info("数据库已存在业务数据，跳过示例数据初始化")
            # 直接返回，后面的生成逻辑都不执行
            return
        # 创建随机生成器，固定种子 2026，保证每次生成的数据完全一样，方便复现
        rng = random.Random(2026)
        # 取今天的日期，作为所有日期数据的基准点
        today = date.today()
        # 生成最近 18 个月的月份列表，从早到晚升序排列
        months = _month_sequence(18, today)
        # 第一步，生成组织基础数据：区域、品类、供应商、仓库、门店、员工
        _seed_organization(cursor, rng, today)
        # 第二步，生成核心业务数据：客户、商品、订单、明细、退款、目标、库存
        _seed_core(cursor, rng, today, months)
        # 第三步，生成客户画像数据：客户地址、客户跟进、商品供应商关系
        _seed_customer_profile(cursor, rng, today)
        # 第四步，生成履约数据：支付流水、发货单、发货明细
        _seed_fulfillment(cursor, rng, today)
        # 第五步，生成营销数据：促销、优惠券、核销、商品评价、营销活动
        _seed_marketing(cursor, rng, today, months)
        # 第六步，生成供应链数据：库存流水、采购单、调拨单
        _seed_supply_chain(cursor, rng, today, months)
        # 第七步，生成财务和服务数据：发票、费用报销、客服工单、工单回复、部门预算
        _seed_finance_service(cursor, rng, today, months)
    # 游标退出后统一提交事务，把生成的所有数据真正写进数据库
    conn.commit()
