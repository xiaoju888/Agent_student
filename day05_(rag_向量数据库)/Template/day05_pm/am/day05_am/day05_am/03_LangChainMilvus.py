#1.导入格式化工具
from pprint import pprint
from pymilvus import MilvusClient,DataType


#1.实例化Milvus客户端
client = MilvusClient(uri="./milvus_demo.db")

#2,构建chema集合
def build_schema():
    return(
        MilvusClient.create_schema(
            #1.开启逐渐自动生成
            auto_id=True,
            #开启动态字段
            enable_dynamic_field=True,
        )
        #增加ID字段
        .add_field(field_name="id",datatype=DataType.INT64,is_primary=True)
        .add_field(field_name="vector",datatype=DataType.FLOAT_VECTOR,dim=768)
        .add_field(field_name="text",datatype=DataType.VARCHAR,max_length=1024)
        .add_field(field_name="metadata",datatype=DataType.JSON)
)

#3.构建索引参数对象 向量数据库必须建立索引 向量检索才能块 不建索引 非常慢
def build_index():
    #1.创建索引参数容器对象 用来存放多个字段的索引配置
    index_params = MilvusClient.prepare_index_params()
    #2.调用方法 给那个字段键索引
    index_params.add_index(
        field_name="vector",
        #设置自动索引 milvus内部自动根据向量数量、维度 自动选择合适的索引算法
        index_type="AUTOINDEX",
        #L2欧式距离 数值越小代表两个向量越相似
        metric_type="L2",
    )
    #把索引对象返回回去
    return index_params

#4.集合创建前判断逻辑
#判断当前milvus中实例中是否存在集合
if client.has_collection(collection_name="demo_collection"):
    #如果集合存在 那我就drop删除旧集合 避免重复创建 报错
    #注意：milvus删除集合不会立刻释放磁盘空间 只是逻辑标记删除 后台GC垃圾回收进程异步清理磁盘
    client.drop_collection(collection_name="demo_collection")

#5.正式创建集合
client.create_collection(
    collection_name="demo_collection",
    schema=build_schema(),
    index_params=build_index()
)

#列出当前所有集合名称 返回列表
print(client.list_collections())
pprint(client.describe_collection(collection_name="demo_collection"))
#查看索引列表list_indexes 作用：返回当前集合上，所有建立过索引的字段名称列表
pprint(client.list_indexes(collection_name="demo_collection"))


"""
{'aliases': [], 集合别名 没有设置别名 就是空列表
 'auto_id': True,代码设置的自动主键
 'collection_id': 0,
 'collection_name': 'demo_collection', 集合名称
 'consistency_level': 0,
 'consistency_level_name': 'Strong', 一致性基本 strong强一致性 写入后立刻可见
 'description': '',
 'enable_dynamic_field': True, 动态字段开关 可以插入没有定义的额外的字段
 'enable_namespace': False,
 'fields': [{'auto_id': True,
             'description': '',
             'field_id': 0,
             'is_primary': True,
             'name': 'id',
             'params': {},
             'type': <DataType.INT64: 5>},主键ID
            {'description': '',
             'field_id': 0,
             'name': 'vector',
             'params': {'dim': 768},
             'type': <DataType.FLOAT_VECTOR: 101>},
            {'description': '',
             'field_id': 0,
             'name': 'text',
             'params': {'max_length': 1024},
             'type': <DataType.VARCHAR: 21>},
            {'description': '',
             'field_id': 0,
             'name': 'metadata',
             'params': {},
             'type': <DataType.JSON: 23>}],
 'functions': [],
 'num_partitions': 1, 分区数量 默认1个分区
 'num_shards': 1,  分片数量 本地单机 模式 固定1个分片
 'properties': {},
 'schema_version': 0}

"""
print("==================")
#1.list_indexes ：返回字段名称列表，只告诉你哪些字段创建了索引 看不到索引参数
#2.describe_index:查看索引完整信息，索引类型、autoindex、度量、参数等
index_detail = client.describe_index(collection_name="demo_collection", index_name="vector")
pprint(index_detail)
#state': 'Finished' 索引工作已经就绪 可以正常执行向量检索
#Pending：正在构建
#Failed构建失败
