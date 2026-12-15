# MySQL 问数 SQL 示例

这些示例只用于检索增强和 few-shot 参考，不是固定回答模板。实际 SQL 由 DeepSeek 根据表结构和用户问题生成，并且必须经过 `services/guard.py` 检查。

## 通用约束
- MySQL 8.0，默认开启 `ONLY_FULL_GROUP_BY`：非聚合列必须出现在 `GROUP BY` 中。
- 只生成单条 `SELECT` 或 `WITH ... SELECT`，只访问 34 张业务表。
- 有效销售额默认 `orders.status = 'paid'`；退款单独从 `refunds` 计算。
- 月份统一用 MySQL 的 `DATE_FORMAT(date_column, '%Y-%m')`，不要使用其他数据库的日期方言。
- 先聚合再 JOIN，避免 `order_items`、`refunds`、`targets` 造成 fanout 放大金额。
- 中文别名用反引号；`rank` 等 MySQL 保留字必须加反引号。

## 地区销售额
问题：各区域销售额是多少
```sql
SELECT o.region AS `区域`,
       ROUND(SUM(o.amount), 2) AS `销售额`,
       COUNT(*) AS `订单数`
FROM orders o
WHERE o.status = 'paid'
GROUP BY o.region
ORDER BY `销售额` DESC
LIMIT 100;
```

## 最近 6 个月月度趋势
问题：最近 6 个月销售额趋势
```sql
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS `月份`,
       ROUND(SUM(o.amount), 2) AS `销售额`,
       COUNT(*) AS `订单数`
FROM orders o
WHERE o.status = 'paid'
  AND o.order_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY `月份`
LIMIT 100;
```

## 各渠道退款率
问题：各渠道退款率对比
```sql
SELECT p.channel AS `渠道`,
       ROUND(COALESCE(r.refund_amount, 0) / NULLIF(p.paid_amount, 0) * 100, 2) AS `退款率`
FROM (
    SELECT channel, SUM(amount) AS paid_amount
    FROM orders
    WHERE status = 'paid'
    GROUP BY channel
) p
LEFT JOIN (
    SELECT o.channel, SUM(rf.amount) AS refund_amount
    FROM refunds rf
    JOIN orders o ON o.id = rf.order_id
    GROUP BY o.channel
) r ON r.channel = p.channel
ORDER BY `退款率` DESC
LIMIT 100;
```

## 各区域客单价
问题：各区域客单价
```sql
SELECT o.region AS `区域`,
       ROUND(AVG(o.amount), 2) AS `客单价`,
       COUNT(*) AS `订单数`
FROM orders o
WHERE o.status = 'paid'
GROUP BY o.region
ORDER BY `客单价` DESC
LIMIT 100;
```

## 本月目标完成率
问题：本月各区域目标完成率
```sql
WITH sales AS (
    SELECT region,
           DATE_FORMAT(order_date, '%Y-%m') AS month,
           SUM(amount) AS sales_amount
    FROM orders
    WHERE status = 'paid'
      AND DATE_FORMAT(order_date, '%Y-%m') = DATE_FORMAT(CURDATE(), '%Y-%m')
    GROUP BY region, DATE_FORMAT(order_date, '%Y-%m')
)
SELECT t.region AS `区域`,
       ROUND(COALESCE(s.sales_amount, 0), 2) AS `销售额`,
       ROUND(t.target_amount, 2) AS `目标`,
       ROUND(COALESCE(s.sales_amount, 0) / NULLIF(t.target_amount, 0) * 100, 2) AS `完成率`
FROM targets t
LEFT JOIN sales s ON s.region = t.region AND s.month = t.month
WHERE t.month = DATE_FORMAT(CURDATE(), '%Y-%m')
ORDER BY `完成率` DESC
LIMIT 100;
```

## 最新库存预警
问题：哪些商品低于安全库存
```sql
SELECT p.name AS `商品`,
       p.category AS `品类`,
       i.region AS `区域`,
       i.stock_qty AS `当前库存`,
       i.safety_stock AS `安全库存`,
       (i.safety_stock - i.stock_qty) AS `缺口`
FROM inventory i
JOIN products p ON p.id = i.product_id
WHERE i.snapshot_date = (SELECT MAX(snapshot_date) FROM inventory)
  AND i.stock_qty < i.safety_stock
ORDER BY `缺口` DESC
LIMIT 100;
```

## 客户消费排行（触发 PII 审批）
问题：消费额最高的客户
```sql
SELECT c.name AS `客户`,
       c.segment AS `客户分层`,
       ROUND(SUM(o.amount), 2) AS `消费额`
FROM customers c
JOIN orders o ON o.customer_id = c.id
WHERE o.status = 'paid'
GROUP BY c.id, c.name, c.segment
ORDER BY `消费额` DESC
LIMIT 10;
```

## 商品销量排行
问题：销量最高的商品
```sql
SELECT p.name AS `商品`,
       p.category AS `品类`,
       SUM(oi.quantity) AS `销量`,
       ROUND(SUM(oi.amount), 2) AS `销售额`
FROM order_items oi
JOIN products p ON p.id = oi.product_id
JOIN orders o ON o.id = oi.order_id
WHERE o.status = 'paid'
GROUP BY p.id, p.name, p.category
ORDER BY `销量` DESC
LIMIT 10;
```

## 品类销售额占比
问题：各品类销售额占比
```sql
SELECT p.category AS `品类`,
       ROUND(SUM(oi.amount), 2) AS `销售额`
FROM order_items oi
JOIN products p ON p.id = oi.product_id
JOIN orders o ON o.id = oi.order_id
WHERE o.status = 'paid'
GROUP BY p.category
ORDER BY `销售额` DESC
LIMIT 100;
```

## 最近订单明细
问题：最近的订单
```sql
SELECT o.order_no AS `订单号`,
       o.order_date AS `下单日期`,
       o.region AS `区域`,
       o.channel AS `渠道`,
       o.amount AS `金额`,
       o.status AS `状态`
FROM orders o
ORDER BY o.order_date DESC, o.id DESC
LIMIT 20;
```

## 华南最近 12 个月趋势
问题：华南最近一年的销售额趋势
```sql
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS `月份`,
       ROUND(SUM(o.amount), 2) AS `销售额`,
       COUNT(*) AS `订单数`
FROM orders o
WHERE o.status = 'paid'
  AND o.region = '华南'
  AND o.order_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY `月份`
LIMIT 100;
```

## 退款原因分布
问题：退款原因有哪些，金额多少
```sql
SELECT r.reason AS `退款原因`,
       COUNT(*) AS `退款笔数`,
       ROUND(SUM(r.amount), 2) AS `退款金额`
FROM refunds r
GROUP BY r.reason
ORDER BY `退款金额` DESC
LIMIT 100;
```

## 品类毛利
问题：各品类毛利是多少
```sql
SELECT p.category AS `品类`,
       ROUND(SUM(oi.amount - oi.quantity * p.cost), 2) AS `毛利`
FROM order_items oi
JOIN products p ON p.id = oi.product_id
JOIN orders o ON o.id = oi.order_id
WHERE o.status = 'paid'
GROUP BY p.category
ORDER BY `毛利` DESC
LIMIT 100;
```

## 区域 × 渠道交叉
问题：各区域各渠道销售额
```sql
SELECT o.region AS `区域`,
       o.channel AS `渠道`,
       ROUND(SUM(o.amount), 2) AS `销售额`
FROM orders o
WHERE o.status = 'paid'
GROUP BY o.region, o.channel
ORDER BY `区域`, `销售额` DESC
LIMIT 100;
```

## 各支付方式实收金额
问题：各支付方式实收金额和笔数
```sql
SELECT method AS `支付方式`,
       COUNT(*) AS `支付笔数`,
       ROUND(SUM(amount), 2) AS `实收金额`
FROM payments
WHERE status = 'success'
GROUP BY method
ORDER BY `实收金额` DESC
LIMIT 100;
```

## 供应商采购金额排行
问题：采购金额最高的供应商
```sql
SELECT s.supplier_name AS `供应商`,
       COUNT(DISTINCT po.id) AS `采购单数`,
       ROUND(SUM(po.total_amount), 2) AS `采购金额`
FROM purchase_orders po
JOIN suppliers s ON s.id = po.supplier_id
WHERE po.status <> 'cancelled'
GROUP BY s.id, s.supplier_name
ORDER BY `采购金额` DESC
LIMIT 100;
```

## 采购到货及时率
问题：各供应商采购到货及时率
```sql
SELECT s.supplier_name AS `供应商`,
       COUNT(*) AS `已到货单数`,
       SUM(CASE WHEN po.received_date <= po.expected_date THEN 1 ELSE 0 END) AS `准时单数`,
       ROUND(
           SUM(CASE WHEN po.received_date <= po.expected_date THEN 1 ELSE 0 END)
           / COUNT(*) * 100, 2
       ) AS `准时率`
FROM purchase_orders po
JOIN suppliers s ON s.id = po.supplier_id
WHERE po.status = 'received'
  AND po.received_date IS NOT NULL
GROUP BY s.id, s.supplier_name
ORDER BY `准时率` DESC
LIMIT 100;
```

## 优惠券核销率
问题：各优惠券核销率
```sql
SELECT c.coupon_name AS `优惠券`,
       c.total_qty AS `发行量`,
       COUNT(cu.id) AS `核销量`,
       ROUND(COUNT(cu.id) / NULLIF(c.total_qty, 0) * 100, 2) AS `核销率`
FROM coupons c
LEFT JOIN coupon_usages cu ON cu.coupon_id = c.id
GROUP BY c.id, c.coupon_name, c.total_qty
ORDER BY `核销率` DESC
LIMIT 100;
```

## 工单解决率
问题：各分类客服工单解决率
```sql
SELECT category AS `工单分类`,
       COUNT(*) AS `工单数`,
       SUM(CASE WHEN status IN ('resolved', 'closed') THEN 1 ELSE 0 END) AS `已解决`,
       ROUND(
           SUM(CASE WHEN status IN ('resolved', 'closed') THEN 1 ELSE 0 END)
           / COUNT(*) * 100, 2
       ) AS `解决率`
FROM tickets
GROUP BY category
ORDER BY `解决率` DESC
LIMIT 100;
```

## 商品好评率
问题：商品好评率排行
```sql
SELECT p.name AS `商品`,
       COUNT(*) AS `评价数`,
       ROUND(AVG(pr.rating), 2) AS `平均评分`,
       ROUND(
           SUM(CASE WHEN pr.rating >= 4 THEN 1 ELSE 0 END)
           / COUNT(*) * 100, 2
       ) AS `好评率`
FROM product_reviews pr
JOIN products p ON p.id = pr.product_id
GROUP BY p.id, p.name
ORDER BY `好评率` DESC, `评价数` DESC
LIMIT 100;
```

## 库存流水净变动
问题：各商品最近 3 个月库存净变动
```sql
SELECT p.name AS `商品`,
       SUM(im.quantity) AS `净变动`
FROM inventory_movements im
JOIN products p ON p.id = im.product_id
WHERE im.movement_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH)
GROUP BY p.id, p.name
ORDER BY `净变动` ASC
LIMIT 100;
```
