# 智云零售指标口径手册

## 有效销售额
有效销售额 = 已支付订单的 `orders.amount` 合计。计算时必须加 `orders.status = 'paid'`；退款订单不计入有效销售额。`orders.amount` 是折后净额，已经扣掉 `discount_amount`。GMV 通常指提交订单金额（含未支付/已取消），本系统默认展示的是有效销售额，不是 GMV。

## 退款率
金额口径的退款率 = `refunds.amount` 合计 / 同期 `orders.status = 'paid'` 的订单金额。分子和分母都要限定同一时间范围；分母不要用 `refunded` 订单金额，否则会把退款订单重复计入。订单数口径的退款率 = 有退款记录的订单数 / 已支付订单数。对外汇报时必须说明使用的是金额口径还是订单数口径。

## 分品类退款率
分品类退款率需要把 `refunds` 关联 `orders`，再通过 `order_items` 关联 `products` 得到品类。也可以使用 `orders.category` 做快速分组，但它表示订单主品类，不等同于明细品类。两种口径不能混用。

## 区域销售额
区域销售额 = 按 `orders.region` 分组后，对 `orders.amount` 求和，只统计 `status = 'paid'`。当前订单覆盖华北、华南、华东、华中、西南 5 个核心区域；`regions` 主数据共 20 个区域，东北、西北等区域当前暂无订单数据。区域归属以订单表为准；`customers.region` 只用于客户分布分析。

## 品类销售额
品类销售额优先按 `order_items` 关联 `products.category`，对 `order_items.amount` 求和；`orders.category` 是订单主品类，只适合快速统计。比较品类贡献时建议使用明细口径，并注意一单多商品导致的明细金额放大。

## 渠道销售额
渠道销售额 = 按 `orders.channel` 分组后，对已支付订单金额求和。当前渠道为直营、电商、渠道、电话。

## 客单价
客单价 = 有效销售额 / 已支付订单数，等价于 `AVG(orders.amount)`。分母只算 `status = 'paid'`，避免退款和取消订单把客单价拉低。

## 目标完成率
目标完成率 = 当月有效销售额 / 当月区域目标 × 100%。目标在 `targets` 表，按 `month`（YYYY-MM）和 `region` 存储。`targets` 与订单明细直接 JOIN 会产生 fanout，正确做法是先把订单按区域和月份聚合，再与目标表一对一 JOIN。

## 月度趋势与环比
月度分组使用 `DATE_FORMAT(order_date, '%Y-%m')`；本月范围使用 `DATE_FORMAT(CURDATE(), '%Y-%m')`；最近 N 个月使用 `DATE_SUB(CURDATE(), INTERVAL N MONTH)`。环比 =（本月 - 上月）/ 上月 × 100%，只有上月不为 0 时才计算。MySQL 8 默认开启 `ONLY_FULL_GROUP_BY`，非聚合列必须出现在 `GROUP BY` 中。

## 订单状态分布
订单状态包括 `paid`（已支付）、`pending`（待支付）、`refunded`（已退款）、`cancelled`（已取消）。状态分布可以按订单数或金额统计，回答时要写清楚使用哪一种。销售分析默认只统计 `paid`。

## 库存预警
库存预警 = 最新快照中 `stock_qty < safety_stock` 的商品。`inventory` 按商品、区域、快照日期存储；缺口 = 安全库存 - 当前库存。最新快照条件为 `snapshot_date = (SELECT MAX(snapshot_date) FROM inventory)`，不要汇总历史快照。

## 新增客户
新增客户按 `customers.created_at` 的月份统计，表示当月首次建档的客户数量；它不等于当月下单客户数，两者不要混用。

## 毛利与毛利率
毛利 = 明细金额 - 成本，可使用 `order_items.amount - order_items.quantity * products.cost`；毛利率 = 毛利 / 明细金额 × 100%。退款订单不计入有效毛利。跨表统计时先聚合明细，再与订单表关联，避免重复计算。

## 实收金额与支付方式
实收金额 = `payments.status='success'` 的 `payments.amount` 合计。按支付方式分析时使用 `payments.method`；`refunded` 的支付流水不计入实收，`failed` 表示支付失败。实收金额与有效销售额口径不同：前者看资金到账，后者看订单状态。

## 发货时效
发货时效 = `shipments.ship_date` 减 `orders.order_date`，按订单计算天数后取平均值。已退款订单的发货单状态为 `returned`，做履约分析时应排除。统计仓库发货量时按 `shipments.warehouse_id` 分组。

## 采购到货及时率
采购到货及时率 = `received_date <= expected_date` 的已到货采购单数 / `status='received'` 的采购单数 × 100%。`purchase_orders.total_amount` 是采购金额，`purchase_order_items.amount` 是明细金额，两者不要重复汇总。

## 优惠券核销率
优惠券核销率 = `coupon_usages` 记录数 / `coupons.total_qty` × 100%；按券种分析时先按 `coupon_id` 聚合核销记录，再与 `coupons` 表一对一 JOIN，避免一对多导致发行量放大。

## 客服工单解决率
工单解决率 = `status IN ('resolved','closed')` 的工单数 / 工单总数 × 100%。平均响应时长可用 `ticket_replies.reply_at` 与 `tickets.created_at` 的差值计算；客户回复（`is_customer=1`）不计入首次响应。

## 商品好评率
商品好评率 = 评分大于等于 4 的评价数 / 评价总数 × 100%，平均评分为 `AVG(product_reviews.rating)`。分析商品质量时结合 `sentiment` 和差评内容，不要只看评分。

## 预算执行率
预算执行率 = `budgets.actual_amount / budgets.budget_amount` × 100%，按部门、区域和月份分析。费用报销 `expenses.amount` 与预算是两个口径，不能直接替代。
