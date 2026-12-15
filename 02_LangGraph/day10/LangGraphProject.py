"""
智能电商运营agent：
项目需求：
    1.核心能力：
        1.自由问答：用户任意自然语言提问，不限制句式
        2.自动意图识别：数据分析/查知识库/闲聊 全自动判断
    2.数据分析能力：
        1.查销量、查销售查爆款排名
        2.查用户评论、差评点分析
        3.查库存、库存汉峪金谷
        4.一件生成完整的运营周报
    3.知识库能力：
        1.查好运营SOP、选品标准、促销规则
        2.基于运营手册回答，不编造
    4.工作流能力：
        1.多节点状态流转
        2.多条件分支路由
        3。周报场景人在回路审核
        4.checkpoint会话记忆、中断恢复
        5.task处理文件写入副作用、防重放
"""
from pathlib import Path
from typing import TypedDict, Literal, Optional

from dotenv import load_dotenv
import os

from langchain.chat_models import init_chat_model
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import task
import pandas as pd
from langgraph.graph import StateGraph,START,END

load_dotenv()

#1.获取文件的路径
BASE_DIR = Path(__file__).resolve().parent

#2.创建向量化对象 用于管向量数据库
embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

#3.定义向量数据库持久化文件夹路径
persist_dir = str(BASE_DIR / "chroma_shop_db")


#4.构建RAG知识库
def build_kb(emb):
    """爱在运营手册，构建向量数据库"""
    #1.open 打开运营手册文件，
    with open(BASE_DIR / "operation_manual.txt", "r",encoding="utf-8") as f:
        text = f.read()
    #2.使用递归字符分割器
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120,
                                              separators=["##", "\n\n", "\n", "。", "，", ""])
    #3.传入完整原始大文本
    split_text_list = text_splitter.split_text(text)
    docs=[]
    #遍历切分后的文本片段，包装成langchain的document对象
    for chunk_text in split_text_list:
        #过滤空白片段，避免空文本入库浪费向量空间
        if chunk_text.strip():
            docs.append(Document(page_content=chunk_text.strip()))
    #接收文档列表 完成文本向量化，存入本地磁盘
    db = Chroma.from_documents(docs, emb, persist_directory=str(BASE_DIR / "chroma_ecom_kb"))
    #把向量数据库转换为检索器对象
    return db.as_retriever(search_kwargs={"k":2})

#调用函数 把实例号的嵌入模型 传入
kb_retriever = build_kb(embeddings)

#构建大模型对象
llm = init_chat_model(model="deepseek-flash", temperature=0, api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

#全局状态定义
class AgentState(TypedDict):
    user_query: str
    intent:Literal["data","kn","chat","report",None]
    answer:str
    sales_summary:str
    review_summary:str
    inventory_alert:str
    roi_summary:str
    draft_report:str
    audit_result:Literal["pass","reject",None]
    audit_comment:Optional[str]
#实例化内存检查点
checkpointer = InMemorySaver()

#task副作用任何
@task
def save_report_file(content:str):
    """副作用：保存最终周报文件"""
    print("=========@task：保存周报文件=============")
    with open("ecom_weekly_report.md","w",encoding="utf-8") as f:
        f.write(content)
    return "报告已保存"

@task
def save_log(text:str):
    with open("ecom_agent_log.txt","a",encoding="utf-8") as f:
        f.write(text+"\n")
    return

#定义业务节点：
def node_intent(state:AgentState):
    """节点1：意图识别（自由回答核心）"""
    print("============ 节点1：意图识别===============")
    #构建提示词模版
    prompt = ChatPromptTemplate.from_template("""
    你是电商助手意图识别器，只返回一个单词：data /  kb / chat / report
    规则：
    data：查某个具体数据（销量、库存、评论、ROI），回答一句话就行
    report：要做完整周报、阅读分析、汇总报告
    kb：问公司运营SOP、选品标准、促销规则
    chat：闲聊，和工作无关
    用户问题：{q}
    只输出单词，不要多余文字""")
    #format填充模版 把状态总的用户提问添加到占位符中，调用大模型发送请求
    res = llm.invoke(prompt.format(q=state["user_query"]))
    #拿到大模型樊麾的字符串 去掉前后空格换行
    intent = res.content.strip()
    print("识别意图：",intent)
    return {"intent":intent}

def node_data_query(state:AgentState):
    """单数据查询节点 比如说一：蓝牙耳机卖了多少，这里直接查数据"""
    print("====== 节点2：查询单条业务数据==========")
    #使用pandas 读取三份业务csv表格的数据
    sales_df = pd.read_csv("sales_data.csv")
    review_df = pd.read_csv("reviews_data.csv")
    inv_df = pd.read_csv("inventory_data.csv")

    #使用to_string 把dataframe表格转换为文本字符串 去掉pandas的行索引 传给大模型
    sales_text = sales_df.to_string(index=False)
    inv_text = inv_df.to_string(index=False)
    review_text = review_df.to_string(index=False)

    #构建数据问答提示词模版，把三份表格全部塞给大模型，让大模型基于表格回答问题
    prompt = ChatPromptTemplate.from_template("""
    你是数据助手，根据下面表格数据，简洁回答用户问题，只给答案，不要多余解释。
    【销售数据】{sales}
    【库存数据】{inv}
    【评论数据】{review}
    用户问题：{q}""")

    #填充模版 调用大模型 获取答案
    ans = llm.invoke(prompt.format(sales=sales_text, inv=inv_text, review=review_text, q=state["user_query"]))
    print("数据回答：",ans.content)
    ##调用save_log 写入操作日志
    save_log(f"【数据查询】{state['user_query']} -> {ans.content}")
    return {"answer":ans.content}

def node_kb_query(state:AgentState):
    """RAG知识库问答节点"""
    print("==============节点3：RAG查运营手册==========")
    #调用全局检索器，传入用户query 返回相似度对高的文档列表
    docs = kb_retriever.invoke(state["user_query"])
    #爱勇列式推导，取出每一个document的page_content正文 用换行拼接成一个长字符串作为上下文content
    context = "\n".join([d.page_content for d in docs])
    #定义RAG的提示词，强制大模型只根据知识库内容问答
    prompt = ChatPromptTemplate.from_template("""
    你是运营SOP助手，严格根据知识库回答，不知道就说不知道。
    知识库：{ctx}
    用户问题：{q}""")

    ans = llm.invoke(prompt.format(ctx=context, q=state["user_query"]))
    print(f"知识库回答：{ans.content}")
    #记录rag问答日志
    save_log(f"【RAG回答】{state['user_query']} -> {ans.content}")
    return {"answer":ans.content}

def node_chat(state:AgentState):
    """节点4：闲聊节点"""
    ans = llm.invoke(f"友好简短回答：{state['user_query']}")
    return {"answer":ans.content}

def node_report_preprocess(state:AgentState):
    """节点5：周报数据预处理 制作周报时走这里 统计全部销售、评论、库存、ROI数据"""
    print("==========节点5：周报数据预处理===========")
    sales_df = pd.read_csv("sales_data.csv")
    review_df = pd.read_csv("reviews_data.csv")
    inv_df = pd.read_csv("inventory_data.csv")
    #1.销量列求和 得到总销量
    total_sales = sales_df["sales_quantity"].sum()
    #2.销售额求和，总销售额
    total_amount = sales_df["sales_amount"].sum()
    #3.按照商品名称分组 求和销售量 降序排序 销量高的在前面
    product_sales = sales_df.groupby("product_name")["sales_quantity"].sum().sort_values(ascending=False)
    #4.初始化销售额汇总字符串
    sales_summary = f"总销量{total_sales}件，总销售额{total_amount}元。TOP3:"
    #遍历分组之后的产品和销量，拼接到销售额摘要字符串
    for name,qty in product_sales.items():
        sales_summary = f"{name}({qty}件)"
    review_lines=[]
    for pid, g in review_df.groupby("product_id"):
        #统计好评数，rating>=4 就算好评
        good = (g["rating"] >= 4).sum()
        #筛选rating<=2差评 取出差评评论文本，转为列表
        bad_comments = g[g["rating"] <= 2]["review_text"].tolist()
        #拼接本条商品评论信息，追加到列表中
        review_lines.append(f"{pid}：好评：{good}条，差评点：{"、".join(bad_comments)}")
    #全部商品评论用分好拼接成一整个大字符串
    review_summary = "：".join(review_lines)

    alters=[]
    for _,row in inv_df.iterrows():
        #判断当前时机库存，小于安全补库 标记需要补货
        if row["stock"]<row["safety_stock"]:
            alters.append(f"{row["product_name"]} 库存：{row["stock"]} <安全线 {row["safety_stock"]} ，需补货")
        else:
            alters.append(f"{row["product_name"]} 库存：{row["stock"]} 充足！！！")
    inventory_alter = "\n".join(alters)

    #广告花费求和
    ad_total = sales_df["ad_cost"].sum()
    #ROI等会余总销售额 /总广告花费
    roi = round(total_amount / ad_total, 2)
    roi_summary = f"总广告花费：{ad_total}元，整体ROI={roi}"
    #把周报原始统计写入日值
    save_log(f"【周报数据】{sales_summary}；{review_summary}；{inventory_alter}；{roi_summary}")

    return {
        "sales_summary":sales_summary,
        "review_summary":review_summary,
        "inventory_alert":inventory_alter,
        "roi_summary":roi_summary
    }

def node_generate_report(state:AgentState):
    """节点6：生成周报初稿"""
    print("=========节点6：生成周报初稿=============")
    note = state.get("audit_comment", "")

    #定义周报生成提示词，强制要求输出内容模块：
    prompt = ChatPromptTemplate.from_template("""
    你是自身电商运营分析师，根据数据生成结构化Markdown周报。
    必须包含：销售情况、评论分析、库存预警、广告ROI、下周建议。
    【销售】{sales}
    【评论】{review}
    【库存】{inv}
    【ROI】{roi}
    修改意见：{note}
    """)

    res = llm.invoke(
        prompt.format(sales=state["sales_summary"], review=state["review_summary"], inv=state["inventory_alert"],
                      roi=state["roi_summary"], note=note))
    print("周报初稿：",res.content)
    return {"draft_report":res.content}

def node_human_audit(state:AgentState):
    """节点7：人工审核 """
    print("===========节点7：人工审核======")
    print(f"\n>>>> 待审核周报：\n{state['draft_report']}")
    print("\n 输入 pass 通过 / reject 驳回+意见")
    user_input = input("审核：")
    if user_input.strip().lower()=="pass":
        return {"audit_result":"pass","audit_comment":""}
    else:
        return {"audit_result":"reject","audit_comment":user_input}

def node_final_report(state:AgentState):
    """节点8：审核通过，保存周报文件"""
    print("============节点8：保存最终周报=======")
    final = f"# 电商运营周报\n\n{state['draft_report']}"
    save_report_file(final)
    return {"answer":"周报已经审核通过，保存为：ecom_weekly_report.md","draft_report":final}

#定义条件路由
def route_intent(state:AgentState)->Literal["data_node","kb_node","chat_node","preprocess_node"]:
    #把状态中识别出来的意图取出
    t = state["intent"]
    if t=="data":
        return "data_node"
    elif t=="kb":
        return "kb_node"
    elif t=="chat":
        return "chat_node"
    else:
        return "preprocess_node"

#审核路由函数
def route_audit(state:AgentState)->Literal["gen_node","final_node"]:
    if state["audit_result"]=="reject":
        return "gen_node"
    else:
        return "final_node"

#构建图、编译
builder = StateGraph(AgentState)

#注册节点
builder.add_node("intent_node",node_intent)
builder.add_node("data_node",node_data_query)
builder.add_node("kb_node",node_kb_query)
builder.add_node("chat_node",node_chat)
builder.add_node("preprocess_node",node_report_preprocess)
builder.add_node("gen_node",node_generate_report)
builder.add_node("audit_node",node_human_audit)
builder.add_node("final_node",node_final_report)

#定义边
builder.add_edge(START,"intent_node")
#添加条件边，
builder.add_conditional_edges("intent_node",route_intent)
builder.add_edge("preprocess_node","gen_node")
builder.add_edge("gen_node","audit_node")
#审核节点条件分支，实现循环
builder.add_conditional_edges("audit_node",route_audit)

builder.add_edge("data_node",END)
builder.add_edge("kb_node",END)
builder.add_edge("chat_node",END)
builder.add_edge("final_node",END)

graph = builder.compile(checkpointer=checkpointer)


if __name__ == '__main__':
    print("===========智能电商运营助手启动============")
    print("你可以随便问：库存、销量、差评、选品标准、做周报....")
    print("输入exit退出\n")

    while True:
        user_q = input("你：")
        if user_q.strip().lower()=="exit":
            print("再见！！！")
            break
        config={"configurable":{"thread_id":f"chat-{pd.Timestamp.now().timestamp()}"}}
        result = graph.invoke(
            {"user_query": user_q, "intent": None, "answer": "", "sales_summary": "", "review_summary": "",
             "inventory_alert": "", "roi_summary": "", "draft_report": "", "audit_comment": None, "audit_result": None},
            config=config)
        print(f"助手：{result['answer']}\n")