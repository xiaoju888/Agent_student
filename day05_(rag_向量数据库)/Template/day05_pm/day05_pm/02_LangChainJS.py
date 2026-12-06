import os
from langchain_docling import DoclingLoader
from langchain_docling.loader import ExportType
from langchain_huggingface import HuggingFaceEmbeddings
from pymilvus import MilvusClient,DataType
from langchain_text_splitters import RecursiveCharacterTextSplitter


#1.创建实例化客户端
client = MilvusClient(uri="./milvus_demo2.db")

#2.定义构建集合schema函数
def build_schema():
    return (
        MilvusClient.create_schema(auto_id=True, enable_dynamic_collection=True)
        .add_field(field_name="id",datatype=DataType.INT64,is_primary=True)
        .add_field(field_name="vector",datatype=DataType.FLOAT_VECTOR,dim=768)
        .add_field(field_name="text",datatype=DataType.VARCHAR,max_length=1024)
        .add_field(field_name="metadata",datatype=DataType.JSON)
    )

#构建向量索引参数函数
def build_index():
    index_params = MilvusClient.prepare_index_params()
    index_params.add_index(
        field_name="vector",
        index_type="HNSW",
        metric_type="L2",
        #索引构建阶段的参数
        params={
            "M":16, #M：图中每个节点最大邻居数量，越大索引占用内存越高 检索效果越好
            "efConstruction":200 #构建索引是搜索广度，数值越大键索引越慢，索引质量越高
        }
    )
    return index_params

#删除就集合 创建全新的向量集合
if client.has_collection(collection_name="demo2_collection"):
    client.drop_collection(collection_name="demo2_collection")

#创建向量集合
client.create_collection(
    collection_name="demo2_collection",
    schema=build_schema(),
    index_params=build_index(),
)

#加载文档：
FILE_PATH="./sample.txt"
loader = DoclingLoader(file_path=FILE_PATH, export_type=ExportType.MARKDOWN)
documents = loader.load()

#文档切分：
chunks = RecursiveCharacterTextSplitter(
    chunk_size=256,  # 把单块长度从512/1024降到256，大幅减少单条文本的token数量
    chunk_overlap=32,
    length_function=len,
    separators=["\n\n", "\n", "，", "。", "！", "......", ""]).split_documents(documents)

#初始化本地嵌入模型：
embed_model = HuggingFaceEmbeddings(model_name=os.path.expanduser("../model/bge-base-zh-v1.5"))


#批量生成向量：
embeddings = embed_model.embed_documents([chunk.page_content for chunk in chunks])

#组装milvus需要插入的数据格式
data=[{
    "vector":embedding,
    "text":chunk.page_content,
    "metadata":chunk.metadata
} for chunk ,embedding in zip(chunks,embeddings)
]

#批量插入向量数据库
res = client.insert(collection_name="demo2_collection", data=data)

#封装检索函数 RAG召回逻辑
def retrieval(query,embed_model,client):
    query_embedding = embed_model.embed_query(query)
    #调用search执行向量相似度检索
    context = client.search(collection_name="demo2_collection", data=[query_embedding], anns_field="vector",
                           search_params={"metric_type": "L2", "params": {"ef": 100}},
                           output_fields=["text", "metadata"], limit=3)
    return context

# 提问：
context = retrieval("不动产被占有了怎么办》", embed_model, client)
print(context)

"""data: [[{'id': 1,
 'distance': 0.4176628887653351,
  'entity': {
  'text': '不动产被他人非法占用时，你可以按从易到难的合法步骤逐步推进维权，全程注意留存所有证据，
  避免采取暴力私力救济引发额外风险。', 
  'metadata': {'source': './sample.txt'}}}, 
  {'id': 3, 'distance': 0.48337218165397644, 
  'entity': {'text': '，
  取罚款、司法拘留等惩戒措施', 'metadata': {'source': './sample.txt'}}}, 
  {'id': 2, 'distance': 0.5290143489837646, 'entity': {'text': '🚨 第一步：固定证据并报警 第一时间拍摄现场照片、录像，记录占用现状 携带不动产权属证明向属地派出所报案，留存报警回执 警方出警记录可作为后续诉讼的核心侵权事实证据 若对方涉嫌非法侵入住宅，警方可直接介入处置 📋 第二步：明确权利归属并催告 整理不动产权证、购房合同、付款凭证等权属材料 向占用人发送书面腾退通知或律师函，限定合理搬离期限 留存通知的送达凭证（快递签收记录、聊天记录截图等） 若权属本身存在争议', 'metadata': {'source': './sample.txt'}}}]]
"""