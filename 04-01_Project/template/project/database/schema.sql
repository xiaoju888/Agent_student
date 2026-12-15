-- 智能问数业务库结构
-- 数据库是所有数据问答的基础
-- 说明：DDL 只放在本文件，Python 代码通过 migration 执行，避免建表语句散落在业务代码里。
-- 规模：34 张业务表 + app_meta 元数据表，覆盖客户、商品、交易、履约、供应链、营销、财务、客服和人力。
-- 注意：表按外键依赖顺序排列；infrastructure/dataset.py 的 BUSINESS_TABLES 必须与此保持一致。

-- ============================================================
-- 一、组织与基础主数据
-- ============================================================

CREATE TABLE IF NOT EXISTS regions (
    id            INT         NOT NULL AUTO_INCREMENT COMMENT '区域ID',
    region_code   VARCHAR(8)  NOT NULL COMMENT '区域编码',
    region_name   VARCHAR(32) NOT NULL COMMENT '区域名称',
    manager_name  VARCHAR(32) NOT NULL COMMENT '区域负责人',
    founded_date  DATE        NOT NULL COMMENT '区域成立日期',
    PRIMARY KEY (id),
    UNIQUE KEY uk_regions_code (region_code),
    UNIQUE KEY uk_regions_name (region_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='区域主数据';

CREATE TABLE IF NOT EXISTS categories (
    id              INT          NOT NULL AUTO_INCREMENT COMMENT '品类ID',
    category_name   VARCHAR(64)  NOT NULL COMMENT '品类名称',
    parent_id       INT          NULL COMMENT '父品类ID',
    category_level  TINYINT      NOT NULL DEFAULT 1 COMMENT '层级：1一级 2二级',
    description     VARCHAR(255) NOT NULL DEFAULT '' COMMENT '品类说明',
    created_at      DATE         NOT NULL COMMENT '创建日期',
    PRIMARY KEY (id),
    UNIQUE KEY uk_categories_name (category_name),
    KEY idx_categories_parent (parent_id),
    CONSTRAINT fk_categories_parent FOREIGN KEY (parent_id) REFERENCES categories (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品品类';

CREATE TABLE IF NOT EXISTS suppliers (
    id             INT           NOT NULL AUTO_INCREMENT COMMENT '供应商ID',
    supplier_code  VARCHAR(16)   NOT NULL COMMENT '供应商编码',
    supplier_name  VARCHAR(128)  NOT NULL COMMENT '供应商名称',
    contact_name   VARCHAR(32)   NOT NULL COMMENT '联系人',
    phone          VARCHAR(32)   NOT NULL COMMENT '联系电话',
    email          VARCHAR(128)  NOT NULL COMMENT '联系邮箱',
    region         VARCHAR(32)   NOT NULL COMMENT '所属区域',
    rating         DECIMAL(3,2)  NOT NULL DEFAULT 4.50 COMMENT '供应商评级',
    status         VARCHAR(16)   NOT NULL DEFAULT 'active' COMMENT 'active/inactive',
    created_at     DATE          NOT NULL COMMENT '合作开始日期',
    PRIMARY KEY (id),
    UNIQUE KEY uk_suppliers_code (supplier_code),
    KEY idx_suppliers_region (region),
    KEY idx_suppliers_status (status),
    CONSTRAINT chk_suppliers_status CHECK (status IN ('active', 'inactive'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='供应商';

CREATE TABLE IF NOT EXISTS warehouses (
    id              INT          NOT NULL AUTO_INCREMENT COMMENT '仓库ID',
    warehouse_code  VARCHAR(16)  NOT NULL COMMENT '仓库编码',
    warehouse_name  VARCHAR(64)  NOT NULL COMMENT '仓库名称',
    region          VARCHAR(32)  NOT NULL COMMENT '所属区域',
    city            VARCHAR(64)  NOT NULL COMMENT '所在城市',
    address         VARCHAR(255) NOT NULL COMMENT '仓库地址',
    capacity        INT          NOT NULL COMMENT '设计容量（件）',
    manager_name    VARCHAR(32)  NOT NULL COMMENT '仓库负责人',
    status          VARCHAR(16)  NOT NULL DEFAULT 'active' COMMENT 'active/inactive',
    created_at      DATE         NOT NULL COMMENT '启用日期',
    PRIMARY KEY (id),
    UNIQUE KEY uk_warehouses_code (warehouse_code),
    KEY idx_warehouses_region (region),
    CONSTRAINT chk_warehouses_status CHECK (status IN ('active', 'inactive'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='仓库';

CREATE TABLE IF NOT EXISTS stores (
    id              INT           NOT NULL AUTO_INCREMENT COMMENT '门店ID',
    store_code      VARCHAR(16)   NOT NULL COMMENT '门店编码',
    store_name      VARCHAR(64)   NOT NULL COMMENT '门店名称',
    region          VARCHAR(32)   NOT NULL COMMENT '所属区域',
    city            VARCHAR(64)   NOT NULL COMMENT '所在城市',
    store_type      VARCHAR(16)   NOT NULL COMMENT '旗舰店/标准店/社区店',
    opened_at       DATE          NOT NULL COMMENT '开业日期',
    area_sqm        DECIMAL(8,2)  NOT NULL COMMENT '营业面积（平方米）',
    employee_count  INT           NOT NULL COMMENT '员工人数',
    status          VARCHAR(16)   NOT NULL DEFAULT 'active' COMMENT 'active/inactive',
    PRIMARY KEY (id),
    UNIQUE KEY uk_stores_code (store_code),
    KEY idx_stores_region (region),
    KEY idx_stores_type (store_type),
    CONSTRAINT chk_stores_status CHECK (status IN ('active', 'inactive'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='门店';

CREATE TABLE IF NOT EXISTS employees (
    id           INT           NOT NULL AUTO_INCREMENT COMMENT '员工ID',
    employee_no  VARCHAR(16)   NOT NULL COMMENT '工号',
    name         VARCHAR(32)   NOT NULL COMMENT '姓名',
    gender       VARCHAR(8)    NOT NULL COMMENT '性别',
    job_title    VARCHAR(32)   NOT NULL COMMENT '岗位',
    department   VARCHAR(32)   NOT NULL COMMENT '部门',
    region       VARCHAR(32)   NOT NULL COMMENT '所属区域',
    store_id     INT           NULL COMMENT '所属门店ID',
    hire_date    DATE          NOT NULL COMMENT '入职日期',
    phone        VARCHAR(32)   NOT NULL COMMENT '手机号',
    email        VARCHAR(128)  NOT NULL COMMENT '工作邮箱',
    salary       DECIMAL(10,2) NOT NULL COMMENT '月薪',
    status       VARCHAR(16)   NOT NULL DEFAULT 'active' COMMENT 'active/leave',
    PRIMARY KEY (id),
    UNIQUE KEY uk_employees_no (employee_no),
    KEY idx_employees_region (region),
    KEY idx_employees_department (department),
    KEY idx_employees_store (store_id),
    CONSTRAINT fk_employees_store FOREIGN KEY (store_id) REFERENCES stores (id),
    CONSTRAINT chk_employees_status CHECK (status IN ('active', 'leave'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='员工';

-- ============================================================
-- 二、客户与商品主数据
-- ============================================================

CREATE TABLE IF NOT EXISTS customers (
    id          INT          NOT NULL AUTO_INCREMENT COMMENT '客户ID',
    name        VARCHAR(64)  NOT NULL COMMENT '客户姓名',
    phone       VARCHAR(32)  NOT NULL COMMENT '手机号',
    email       VARCHAR(128) NOT NULL COMMENT '邮箱',
    city        VARCHAR(64)  NOT NULL COMMENT '城市',
    region      VARCHAR(32)  NOT NULL COMMENT '区域',
    segment     VARCHAR(32)  NOT NULL COMMENT '客户分层',
    created_at  DATE         NOT NULL COMMENT '建档日期',
    PRIMARY KEY (id),
    KEY idx_customers_region (region),
    KEY idx_customers_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='客户';

CREATE TABLE IF NOT EXISTS customer_addresses (
    id              INT          NOT NULL AUTO_INCREMENT COMMENT '地址ID',
    customer_id     INT          NOT NULL COMMENT '客户ID',
    address_type    VARCHAR(16)  NOT NULL COMMENT '收货/账单',
    province        VARCHAR(32)  NOT NULL COMMENT '省份',
    city            VARCHAR(64)  NOT NULL COMMENT '城市',
    district        VARCHAR(64)  NOT NULL COMMENT '区县',
    detail_address  VARCHAR(255) NOT NULL COMMENT '详细地址',
    postal_code     VARCHAR(16)  NOT NULL COMMENT '邮编',
    is_default      TINYINT      NOT NULL DEFAULT 0 COMMENT '是否默认地址',
    created_at      DATE         NOT NULL COMMENT '创建日期',
    PRIMARY KEY (id),
    KEY idx_addresses_customer (customer_id),
    KEY idx_addresses_city (city),
    CONSTRAINT fk_addresses_customer FOREIGN KEY (customer_id) REFERENCES customers (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='客户地址';

CREATE TABLE IF NOT EXISTS customer_followups (
    id                  INT          NOT NULL AUTO_INCREMENT COMMENT '跟进ID',
    customer_id         INT          NOT NULL COMMENT '客户ID',
    employee_id         INT          NOT NULL COMMENT '跟进员工ID',
    followup_date       DATE         NOT NULL COMMENT '跟进日期',
    channel             VARCHAR(16)  NOT NULL COMMENT '电话/微信/上门/邮件',
    content             VARCHAR(255) NOT NULL COMMENT '跟进内容',
    next_followup_date  DATE         NULL COMMENT '下次跟进日期',
    result              VARCHAR(16)  NOT NULL COMMENT '有意向/已成交/暂缓/流失',
    PRIMARY KEY (id),
    KEY idx_followups_customer (customer_id),
    KEY idx_followups_employee (employee_id),
    KEY idx_followups_date (followup_date),
    CONSTRAINT fk_followups_customer FOREIGN KEY (customer_id) REFERENCES customers (id),
    CONSTRAINT fk_followups_employee FOREIGN KEY (employee_id) REFERENCES employees (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='客户跟进记录';

CREATE TABLE IF NOT EXISTS products (
    id          INT           NOT NULL AUTO_INCREMENT COMMENT '商品ID',
    name        VARCHAR(128)  NOT NULL COMMENT '商品名称',
    category    VARCHAR(32)   NOT NULL COMMENT '品类',
    unit_price  DECIMAL(12,2) NOT NULL COMMENT '标准单价',
    cost        DECIMAL(12,2) NOT NULL COMMENT '成本价',
    PRIMARY KEY (id),
    KEY idx_products_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品';

CREATE TABLE IF NOT EXISTS product_suppliers (
    id              INT           NOT NULL AUTO_INCREMENT COMMENT '商品供应商ID',
    product_id      INT           NOT NULL COMMENT '商品ID',
    supplier_id     INT           NOT NULL COMMENT '供应商ID',
    supply_price    DECIMAL(12,2) NOT NULL COMMENT '供货价',
    lead_time_days  INT           NOT NULL COMMENT '供货周期（天）',
    is_primary      TINYINT       NOT NULL DEFAULT 0 COMMENT '是否主供应商',
    created_at      DATE          NOT NULL COMMENT '合作日期',
    PRIMARY KEY (id),
    UNIQUE KEY uk_product_supplier (product_id, supplier_id),
    KEY idx_product_suppliers_supplier (supplier_id),
    CONSTRAINT fk_product_suppliers_product FOREIGN KEY (product_id) REFERENCES products (id),
    CONSTRAINT fk_product_suppliers_supplier FOREIGN KEY (supplier_id) REFERENCES suppliers (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品供应商关系';

-- ============================================================
-- 三、交易与履约
-- ============================================================

CREATE TABLE IF NOT EXISTS orders (
    id               INT           NOT NULL AUTO_INCREMENT COMMENT '订单ID',
    order_no         VARCHAR(32)   NOT NULL COMMENT '订单号',
    customer_id      INT           NOT NULL COMMENT '客户ID',
    region           VARCHAR(32)   NOT NULL COMMENT '订单区域',
    category         VARCHAR(32)   NOT NULL COMMENT '订单主品类',
    amount           DECIMAL(12,2) NOT NULL COMMENT '折后净额',
    discount_amount  DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '折扣金额',
    order_date       DATE          NOT NULL COMMENT '下单日期',
    status           VARCHAR(16)   NOT NULL COMMENT 'paid/pending/refunded/cancelled',
    channel          VARCHAR(32)   NOT NULL COMMENT '销售渠道',
    PRIMARY KEY (id),
    UNIQUE KEY uk_orders_no (order_no),
    KEY idx_orders_date (order_date),
    KEY idx_orders_status_region (status, region),
    KEY idx_orders_customer (customer_id),
    KEY idx_orders_channel (channel),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers (id),
    CONSTRAINT chk_orders_status CHECK (status IN ('paid', 'pending', 'refunded', 'cancelled'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单';

CREATE TABLE IF NOT EXISTS order_items (
    id          INT           NOT NULL AUTO_INCREMENT COMMENT '明细ID',
    order_id    INT           NOT NULL COMMENT '订单ID',
    product_id  INT           NOT NULL COMMENT '商品ID',
    quantity    INT           NOT NULL COMMENT '数量',
    unit_price  DECIMAL(12,2) NOT NULL COMMENT '成交单价',
    amount      DECIMAL(12,2) NOT NULL COMMENT '折后明细金额',
    PRIMARY KEY (id),
    KEY idx_order_items_order (order_id),
    KEY idx_order_items_product (product_id),
    CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES orders (id),
    CONSTRAINT fk_items_product FOREIGN KEY (product_id) REFERENCES products (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单明细';

CREATE TABLE IF NOT EXISTS refunds (
    id           INT           NOT NULL AUTO_INCREMENT COMMENT '退款ID',
    order_id     INT           NOT NULL COMMENT '订单ID',
    refund_date  DATE          NOT NULL COMMENT '退款日期',
    amount       DECIMAL(12,2) NOT NULL COMMENT '退款金额',
    reason       VARCHAR(64)   NOT NULL COMMENT '退款原因',
    PRIMARY KEY (id),
    KEY idx_refunds_order (order_id),
    KEY idx_refunds_date (refund_date),
    CONSTRAINT fk_refunds_order FOREIGN KEY (order_id) REFERENCES orders (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='退款';

CREATE TABLE IF NOT EXISTS payments (
    id               INT           NOT NULL AUTO_INCREMENT COMMENT '支付ID',
    payment_no       VARCHAR(32)   NOT NULL COMMENT '支付流水号',
    order_id         INT           NOT NULL COMMENT '订单ID',
    payment_date     DATE          NOT NULL COMMENT '支付日期',
    method           VARCHAR(16)   NOT NULL COMMENT '微信/支付宝/银行卡/对公转账',
    amount           DECIMAL(12,2) NOT NULL COMMENT '支付金额',
    status           VARCHAR(16)   NOT NULL COMMENT 'success/failed/refunded',
    transaction_ref  VARCHAR(64)   NOT NULL COMMENT '第三方交易号',
    PRIMARY KEY (id),
    UNIQUE KEY uk_payments_no (payment_no),
    KEY idx_payments_order (order_id),
    KEY idx_payments_date (payment_date),
    KEY idx_payments_status (status),
    CONSTRAINT fk_payments_order FOREIGN KEY (order_id) REFERENCES orders (id),
    CONSTRAINT chk_payments_status CHECK (status IN ('success', 'failed', 'refunded'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='支付流水';

CREATE TABLE IF NOT EXISTS shipments (
    id             INT          NOT NULL AUTO_INCREMENT COMMENT '发货单ID',
    shipment_no    VARCHAR(32)  NOT NULL COMMENT '发货单号',
    order_id       INT          NOT NULL COMMENT '订单ID',
    warehouse_id   INT          NOT NULL COMMENT '发货仓库ID',
    ship_date      DATE         NOT NULL COMMENT '发货日期',
    carrier        VARCHAR(32)  NOT NULL COMMENT '承运商',
    tracking_no    VARCHAR(64)  NOT NULL COMMENT '运单号',
    status         VARCHAR(16)  NOT NULL COMMENT 'shipped/delivered/returned',
    PRIMARY KEY (id),
    UNIQUE KEY uk_shipments_no (shipment_no),
    KEY idx_shipments_order (order_id),
    KEY idx_shipments_warehouse (warehouse_id),
    KEY idx_shipments_date (ship_date),
    CONSTRAINT fk_shipments_order FOREIGN KEY (order_id) REFERENCES orders (id),
    CONSTRAINT fk_shipments_warehouse FOREIGN KEY (warehouse_id) REFERENCES warehouses (id),
    CONSTRAINT chk_shipments_status CHECK (status IN ('shipped', 'delivered', 'returned'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='发货单';

CREATE TABLE IF NOT EXISTS shipment_items (
    id             INT NOT NULL AUTO_INCREMENT COMMENT '发货明细ID',
    shipment_id    INT NOT NULL COMMENT '发货单ID',
    order_item_id  INT NOT NULL COMMENT '订单明细ID',
    quantity       INT NOT NULL COMMENT '发货数量',
    PRIMARY KEY (id),
    UNIQUE KEY uk_shipment_item (shipment_id, order_item_id),
    KEY idx_shipment_items_order_item (order_item_id),
    CONSTRAINT fk_shipment_items_shipment FOREIGN KEY (shipment_id) REFERENCES shipments (id),
    CONSTRAINT fk_shipment_items_order_item FOREIGN KEY (order_item_id) REFERENCES order_items (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='发货明细';

-- ============================================================
-- 四、营销与客户反馈
-- ============================================================

CREATE TABLE IF NOT EXISTS promotions (
    id              INT           NOT NULL AUTO_INCREMENT COMMENT '促销ID',
    promotion_name  VARCHAR(128)  NOT NULL COMMENT '促销名称',
    promotion_type  VARCHAR(16)   NOT NULL COMMENT '满减/折扣/赠品/秒杀',
    start_date      DATE          NOT NULL COMMENT '开始日期',
    end_date        DATE          NOT NULL COMMENT '结束日期',
    discount_rate   DECIMAL(5,2)  NOT NULL COMMENT '折扣率（百分比）',
    status          VARCHAR(16)   NOT NULL COMMENT 'planned/active/ended',
    PRIMARY KEY (id),
    KEY idx_promotions_date (start_date, end_date),
    KEY idx_promotions_status (status),
    CONSTRAINT chk_promotions_status CHECK (status IN ('planned', 'active', 'ended'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='促销活动';

CREATE TABLE IF NOT EXISTS coupons (
    id              INT           NOT NULL AUTO_INCREMENT COMMENT '优惠券ID',
    coupon_code     VARCHAR(32)   NOT NULL COMMENT '优惠券码',
    coupon_name     VARCHAR(64)   NOT NULL COMMENT '优惠券名称',
    discount_type   VARCHAR(16)   NOT NULL COMMENT 'fixed/percent',
    discount_value  DECIMAL(10,2) NOT NULL COMMENT '固定金额或百分比',
    min_amount      DECIMAL(10,2) NOT NULL COMMENT '最低使用金额',
    start_date      DATE          NOT NULL COMMENT '生效日期',
    end_date        DATE          NOT NULL COMMENT '失效日期',
    total_qty       INT           NOT NULL COMMENT '发行数量',
    used_qty        INT           NOT NULL DEFAULT 0 COMMENT '已使用数量',
    status          VARCHAR(16)   NOT NULL COMMENT 'active/expired/disabled',
    PRIMARY KEY (id),
    UNIQUE KEY uk_coupons_code (coupon_code),
    KEY idx_coupons_status (status),
    KEY idx_coupons_date (start_date, end_date),
    CONSTRAINT chk_coupons_type CHECK (discount_type IN ('fixed', 'percent')),
    CONSTRAINT chk_coupons_status CHECK (status IN ('active', 'expired', 'disabled'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='优惠券';

CREATE TABLE IF NOT EXISTS coupon_usages (
    id               INT           NOT NULL AUTO_INCREMENT COMMENT '核销ID',
    coupon_id        INT           NOT NULL COMMENT '优惠券ID',
    order_id         INT           NOT NULL COMMENT '订单ID',
    customer_id      INT           NOT NULL COMMENT '客户ID',
    used_at          DATETIME      NOT NULL COMMENT '使用时间',
    discount_amount  DECIMAL(10,2) NOT NULL COMMENT '抵扣金额',
    PRIMARY KEY (id),
    KEY idx_coupon_usages_coupon (coupon_id),
    KEY idx_coupon_usages_order (order_id),
    KEY idx_coupon_usages_customer (customer_id),
    CONSTRAINT fk_coupon_usages_coupon FOREIGN KEY (coupon_id) REFERENCES coupons (id),
    CONSTRAINT fk_coupon_usages_order FOREIGN KEY (order_id) REFERENCES orders (id),
    CONSTRAINT fk_coupon_usages_customer FOREIGN KEY (customer_id) REFERENCES customers (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='优惠券核销';

CREATE TABLE IF NOT EXISTS product_reviews (
    id           INT          NOT NULL AUTO_INCREMENT COMMENT '评价ID',
    product_id   INT          NOT NULL COMMENT '商品ID',
    customer_id  INT          NOT NULL COMMENT '客户ID',
    order_id     INT          NOT NULL COMMENT '订单ID',
    rating       TINYINT      NOT NULL COMMENT '评分1-5',
    review_date  DATE         NOT NULL COMMENT '评价日期',
    content      VARCHAR(255) NOT NULL COMMENT '评价内容',
    sentiment    VARCHAR(16)  NOT NULL COMMENT 'positive/neutral/negative',
    PRIMARY KEY (id),
    KEY idx_reviews_product (product_id),
    KEY idx_reviews_customer (customer_id),
    KEY idx_reviews_date (review_date),
    KEY idx_reviews_rating (rating),
    CONSTRAINT fk_reviews_product FOREIGN KEY (product_id) REFERENCES products (id),
    CONSTRAINT fk_reviews_customer FOREIGN KEY (customer_id) REFERENCES customers (id),
    CONSTRAINT fk_reviews_order FOREIGN KEY (order_id) REFERENCES orders (id),
    CONSTRAINT chk_reviews_rating CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT chk_reviews_sentiment CHECK (sentiment IN ('positive', 'neutral', 'negative'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品评价';

CREATE TABLE IF NOT EXISTS marketing_campaigns (
    id              INT           NOT NULL AUTO_INCREMENT COMMENT '营销活动ID',
    campaign_name   VARCHAR(128)  NOT NULL COMMENT '活动名称',
    channel         VARCHAR(32)   NOT NULL COMMENT '投放渠道',
    start_date      DATE          NOT NULL COMMENT '开始日期',
    end_date        DATE          NOT NULL COMMENT '结束日期',
    budget          DECIMAL(14,2) NOT NULL COMMENT '预算',
    actual_cost     DECIMAL(14,2) NOT NULL COMMENT '实际花费',
    target_orders   INT           NOT NULL COMMENT '目标订单数',
    actual_orders   INT           NOT NULL COMMENT '实际订单数',
    status          VARCHAR(16)   NOT NULL COMMENT 'planned/active/ended',
    PRIMARY KEY (id),
    KEY idx_campaigns_date (start_date, end_date),
    KEY idx_campaigns_channel (channel),
    CONSTRAINT chk_campaigns_status CHECK (status IN ('planned', 'active', 'ended'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='营销活动';

-- ============================================================
-- 五、目标与库存
-- ============================================================

CREATE TABLE IF NOT EXISTS targets (
    id             INT           NOT NULL AUTO_INCREMENT COMMENT '目标ID',
    month          CHAR(7)       NOT NULL COMMENT 'YYYY-MM',
    region         VARCHAR(32)   NOT NULL COMMENT '区域',
    target_amount  DECIMAL(14,2) NOT NULL COMMENT '目标金额',
    PRIMARY KEY (id),
    UNIQUE KEY uk_targets_month_region (month, region)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='区域月度目标';

CREATE TABLE IF NOT EXISTS inventory (
    id             INT         NOT NULL AUTO_INCREMENT COMMENT '库存ID',
    product_id     INT         NOT NULL COMMENT '商品ID',
    region         VARCHAR(32) NOT NULL COMMENT '区域',
    stock_qty      INT         NOT NULL COMMENT '当前库存',
    safety_stock   INT         NOT NULL COMMENT '安全库存',
    snapshot_date  DATE        NOT NULL COMMENT '快照日期',
    PRIMARY KEY (id),
    UNIQUE KEY uk_inventory_snapshot (product_id, region, snapshot_date),
    KEY idx_inventory_snapshot (snapshot_date),
    CONSTRAINT fk_inventory_product FOREIGN KEY (product_id) REFERENCES products (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='库存快照';

CREATE TABLE IF NOT EXISTS inventory_movements (
    id             INT          NOT NULL AUTO_INCREMENT COMMENT '库存流水ID',
    product_id     INT          NOT NULL COMMENT '商品ID',
    warehouse_id   INT          NOT NULL COMMENT '仓库ID',
    movement_type  VARCHAR(16)  NOT NULL COMMENT 'inbound/outbound/sale_return/transfer_in/transfer_out/adjust',
    quantity       INT          NOT NULL COMMENT '变动数量，正入负出',
    movement_date  DATE         NOT NULL COMMENT '变动日期',
    reference_no   VARCHAR(32)  NOT NULL COMMENT '关联单号',
    PRIMARY KEY (id),
    KEY idx_movements_product (product_id),
    KEY idx_movements_warehouse (warehouse_id),
    KEY idx_movements_date (movement_date),
    KEY idx_movements_type (movement_type),
    CONSTRAINT fk_movements_product FOREIGN KEY (product_id) REFERENCES products (id),
    CONSTRAINT fk_movements_warehouse FOREIGN KEY (warehouse_id) REFERENCES warehouses (id),
    CONSTRAINT chk_movements_type CHECK (
        movement_type IN ('inbound', 'outbound', 'sale_return', 'transfer_in', 'transfer_out', 'adjust')
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='库存流水';

-- ============================================================
-- 六、采购与调拨
-- ============================================================

CREATE TABLE IF NOT EXISTS purchase_orders (
    id             INT           NOT NULL AUTO_INCREMENT COMMENT '采购单ID',
    po_no          VARCHAR(32)   NOT NULL COMMENT '采购单号',
    supplier_id    INT           NOT NULL COMMENT '供应商ID',
    warehouse_id   INT           NOT NULL COMMENT '收货仓库ID',
    order_date     DATE          NOT NULL COMMENT '采购日期',
    expected_date  DATE          NOT NULL COMMENT '预计到货日期',
    received_date  DATE          NULL COMMENT '实际到货日期',
    status         VARCHAR(16)   NOT NULL COMMENT 'pending/approved/received/cancelled',
    total_amount   DECIMAL(14,2) NOT NULL COMMENT '采购金额',
    PRIMARY KEY (id),
    UNIQUE KEY uk_purchase_orders_no (po_no),
    KEY idx_purchase_orders_supplier (supplier_id),
    KEY idx_purchase_orders_warehouse (warehouse_id),
    KEY idx_purchase_orders_date (order_date),
    CONSTRAINT fk_purchase_orders_supplier FOREIGN KEY (supplier_id) REFERENCES suppliers (id),
    CONSTRAINT fk_purchase_orders_warehouse FOREIGN KEY (warehouse_id) REFERENCES warehouses (id),
    CONSTRAINT chk_purchase_orders_status CHECK (status IN ('pending', 'approved', 'received', 'cancelled'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='采购单';

CREATE TABLE IF NOT EXISTS purchase_order_items (
    id                 INT           NOT NULL AUTO_INCREMENT COMMENT '采购明细ID',
    purchase_order_id  INT           NOT NULL COMMENT '采购单ID',
    product_id         INT           NOT NULL COMMENT '商品ID',
    quantity           INT           NOT NULL COMMENT '采购数量',
    unit_cost          DECIMAL(12,2) NOT NULL COMMENT '采购单价',
    amount             DECIMAL(14,2) NOT NULL COMMENT '采购金额',
    PRIMARY KEY (id),
    KEY idx_po_items_order (purchase_order_id),
    KEY idx_po_items_product (product_id),
    CONSTRAINT fk_po_items_order FOREIGN KEY (purchase_order_id) REFERENCES purchase_orders (id),
    CONSTRAINT fk_po_items_product FOREIGN KEY (product_id) REFERENCES products (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='采购明细';

CREATE TABLE IF NOT EXISTS stock_transfers (
    id                 INT          NOT NULL AUTO_INCREMENT COMMENT '调拨单ID',
    transfer_no        VARCHAR(32)  NOT NULL COMMENT '调拨单号',
    from_warehouse_id  INT          NOT NULL COMMENT '调出仓库ID',
    to_warehouse_id    INT          NOT NULL COMMENT '调入仓库ID',
    transfer_date      DATE         NOT NULL COMMENT '调拨日期',
    status             VARCHAR(16)  NOT NULL COMMENT 'pending/in_transit/completed/cancelled',
    total_qty          INT          NOT NULL COMMENT '调拨总数量',
    PRIMARY KEY (id),
    UNIQUE KEY uk_stock_transfers_no (transfer_no),
    KEY idx_transfers_from (from_warehouse_id),
    KEY idx_transfers_to (to_warehouse_id),
    KEY idx_transfers_date (transfer_date),
    CONSTRAINT fk_transfers_from FOREIGN KEY (from_warehouse_id) REFERENCES warehouses (id),
    CONSTRAINT fk_transfers_to FOREIGN KEY (to_warehouse_id) REFERENCES warehouses (id),
    CONSTRAINT chk_transfers_status CHECK (status IN ('pending', 'in_transit', 'completed', 'cancelled'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='仓库调拨单';

CREATE TABLE IF NOT EXISTS stock_transfer_items (
    id           INT NOT NULL AUTO_INCREMENT COMMENT '调拨明细ID',
    transfer_id  INT NOT NULL COMMENT '调拨单ID',
    product_id   INT NOT NULL COMMENT '商品ID',
    quantity     INT NOT NULL COMMENT '调拨数量',
    PRIMARY KEY (id),
    KEY idx_transfer_items_transfer (transfer_id),
    KEY idx_transfer_items_product (product_id),
    CONSTRAINT fk_transfer_items_transfer FOREIGN KEY (transfer_id) REFERENCES stock_transfers (id),
    CONSTRAINT fk_transfer_items_product FOREIGN KEY (product_id) REFERENCES products (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='调拨明细';

-- ============================================================
-- 七、财务与客服
-- ============================================================

CREATE TABLE IF NOT EXISTS invoices (
    id            INT           NOT NULL AUTO_INCREMENT COMMENT '发票ID',
    invoice_no    VARCHAR(32)   NOT NULL COMMENT '发票号',
    order_id      INT           NOT NULL COMMENT '订单ID',
    customer_id   INT           NOT NULL COMMENT '客户ID',
    invoice_type  VARCHAR(32)   NOT NULL COMMENT '增值税普通发票/增值税专用发票/电子发票',
    issue_date    DATE          NOT NULL COMMENT '开票日期',
    amount        DECIMAL(12,2) NOT NULL COMMENT '价税合计',
    tax_rate      DECIMAL(5,2)  NOT NULL COMMENT '税率（百分比）',
    tax_amount    DECIMAL(12,2) NOT NULL COMMENT '税额',
    status        VARCHAR(16)   NOT NULL COMMENT 'issued/void',
    PRIMARY KEY (id),
    UNIQUE KEY uk_invoices_no (invoice_no),
    KEY idx_invoices_order (order_id),
    KEY idx_invoices_customer (customer_id),
    KEY idx_invoices_date (issue_date),
    CONSTRAINT fk_invoices_order FOREIGN KEY (order_id) REFERENCES orders (id),
    CONSTRAINT fk_invoices_customer FOREIGN KEY (customer_id) REFERENCES customers (id),
    CONSTRAINT chk_invoices_status CHECK (status IN ('issued', 'void'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='发票';

CREATE TABLE IF NOT EXISTS expenses (
    id            INT           NOT NULL AUTO_INCREMENT COMMENT '费用ID',
    expense_no    VARCHAR(32)   NOT NULL COMMENT '报销单号',
    employee_id   INT           NOT NULL COMMENT '报销员工ID',
    department    VARCHAR(32)   NOT NULL COMMENT '部门',
    expense_type  VARCHAR(16)   NOT NULL COMMENT '差旅/招待/办公/广告/物流',
    expense_date  DATE          NOT NULL COMMENT '费用日期',
    amount        DECIMAL(12,2) NOT NULL COMMENT '金额',
    status        VARCHAR(16)   NOT NULL COMMENT 'draft/approved/paid/rejected',
    description   VARCHAR(255)  NOT NULL COMMENT '费用说明',
    PRIMARY KEY (id),
    UNIQUE KEY uk_expenses_no (expense_no),
    KEY idx_expenses_employee (employee_id),
    KEY idx_expenses_department (department),
    KEY idx_expenses_date (expense_date),
    CONSTRAINT fk_expenses_employee FOREIGN KEY (employee_id) REFERENCES employees (id),
    CONSTRAINT chk_expenses_status CHECK (status IN ('draft', 'approved', 'paid', 'rejected'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='费用报销';

CREATE TABLE IF NOT EXISTS tickets (
    id           INT          NOT NULL AUTO_INCREMENT COMMENT '工单ID',
    ticket_no    VARCHAR(32)  NOT NULL COMMENT '工单号',
    customer_id  INT          NOT NULL COMMENT '客户ID',
    order_id     INT          NULL COMMENT '关联订单ID',
    employee_id  INT          NULL COMMENT '处理员工ID',
    created_at   DATETIME     NOT NULL COMMENT '创建时间',
    category     VARCHAR(16)  NOT NULL COMMENT '物流/售后/产品咨询/投诉/退款',
    priority     VARCHAR(16)  NOT NULL COMMENT 'low/medium/high',
    status       VARCHAR(16)  NOT NULL COMMENT 'open/processing/resolved/closed',
    subject      VARCHAR(255) NOT NULL COMMENT '工单主题',
    closed_at    DATETIME     NULL COMMENT '关闭时间',
    PRIMARY KEY (id),
    UNIQUE KEY uk_tickets_no (ticket_no),
    KEY idx_tickets_customer (customer_id),
    KEY idx_tickets_order (order_id),
    KEY idx_tickets_employee (employee_id),
    KEY idx_tickets_created (created_at),
    KEY idx_tickets_status (status),
    CONSTRAINT fk_tickets_customer FOREIGN KEY (customer_id) REFERENCES customers (id),
    CONSTRAINT fk_tickets_order FOREIGN KEY (order_id) REFERENCES orders (id),
    CONSTRAINT fk_tickets_employee FOREIGN KEY (employee_id) REFERENCES employees (id),
    CONSTRAINT chk_tickets_priority CHECK (priority IN ('low', 'medium', 'high')),
    CONSTRAINT chk_tickets_status CHECK (status IN ('open', 'processing', 'resolved', 'closed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='客服工单';

CREATE TABLE IF NOT EXISTS ticket_replies (
    id           INT          NOT NULL AUTO_INCREMENT COMMENT '回复ID',
    ticket_id    INT          NOT NULL COMMENT '工单ID',
    employee_id  INT          NULL COMMENT '回复员工ID，客户回复为空',
    reply_at     DATETIME     NOT NULL COMMENT '回复时间',
    content      VARCHAR(255) NOT NULL COMMENT '回复内容',
    is_customer  TINYINT      NOT NULL DEFAULT 0 COMMENT '是否客户回复',
    PRIMARY KEY (id),
    KEY idx_ticket_replies_ticket (ticket_id),
    KEY idx_ticket_replies_employee (employee_id),
    CONSTRAINT fk_ticket_replies_ticket FOREIGN KEY (ticket_id) REFERENCES tickets (id),
    CONSTRAINT fk_ticket_replies_employee FOREIGN KEY (employee_id) REFERENCES employees (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='工单回复';

CREATE TABLE IF NOT EXISTS budgets (
    id             INT           NOT NULL AUTO_INCREMENT COMMENT '预算ID',
    department     VARCHAR(32)   NOT NULL COMMENT '部门',
    region         VARCHAR(32)   NOT NULL COMMENT '区域',
    month          CHAR(7)       NOT NULL COMMENT 'YYYY-MM',
    budget_amount  DECIMAL(14,2) NOT NULL COMMENT '预算金额',
    actual_amount  DECIMAL(14,2) NOT NULL COMMENT '实际发生额',
    PRIMARY KEY (id),
    UNIQUE KEY uk_budgets_dept_region_month (department, region, month),
    KEY idx_budgets_month (month),
    KEY idx_budgets_region (region)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='部门月度预算';

-- ============================================================
-- 八、应用元数据
-- ============================================================

CREATE TABLE IF NOT EXISTS app_meta (
    meta_key    VARCHAR(64)  NOT NULL COMMENT '配置键',
    meta_value  VARCHAR(255) NOT NULL COMMENT '配置值',
    updated_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (meta_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='应用元数据';
