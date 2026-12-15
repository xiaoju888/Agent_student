from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_classic.memory import VectorStoreRetrieverMemory
from langchain_classic.chains import ConversationChain
import os
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

llm = init_chat_model(model="deepseek-flash", api_key=os.getenv("DEEPSEEK_API_KEY"),
                        base_url=os.getenv("DEEPSEEK_BASE_URL"))

embeddings = OllamaEmbeddings(model="bge-m3", base_url="http://localhost:11434")

vector_db = Chroma(collection_name="long_memory_arch", embedding_function=embeddings, persist_directory="./memory_arch_db")

retriever = vector_db.as_retriever(k=2)


print("======================================")
#1.记忆抽取层，
def memory_extract(human_input,ai_output):
    """写抽取提示词，告诉大模型抽取规则，只提取事实记忆，不要多余内容"""
    extract_prompt=f"""
    请从下面对话提取关键长期记忆，只输出提取到的事实：
    用户：{human_input}
    AI:  {ai_output}
    只提取需要长期记住的信息，不要多余的废话。
"""
    res = llm.invoke(extract_prompt)
    return res.content

#记忆注入层
def build_prompt_with_memory(user_question,related_memory_list):
    memory_text = "\n".join([doc.page_content for doc in related_memory_list])

    prompt_templdate = ChatPromptTemplate.from_messages(
        [("system","结合下面的长期记忆，回答用户问题，如果记忆没有相关信息，正常回答。\n 长期记忆：{memory}"),
         ("human","{question}")])

    prompt = prompt_templdate.format(memory=memory_text, question=user_question)

    return prompt

#模拟第一次对话 走完四层架构
print("=============1.用户对话 进入记忆抽取层----------")
user_msg="我是王老师，平时讲授langchain课程，需要写讲课案例"
ai_resp="很高兴认识您王老师，我可以帮您编写langchain教学案例"

extract_memory = memory_extract(user_msg, ai_resp)
print("抽取到的长期记忆：",extract_memory)

#记忆存储层 把提炼好的记忆文本存入向量库 自动完成向量化 持久化
vector_db.add_texts([extract_memory])
print("抽取到的记忆已经存入向量数据库（存储层）")


print("===========#提出新问题 触发检索层、注入层=================")
new_question="你知道我的职业，平时做什么工作吗？"
related_memory_docs = retriever.invoke(new_question)
print("检索层找出相关记忆：",related_memory_docs[0].page_content)
#记忆注入层 ：调用函数 把检索出来的用户问题 组装成完整的提示词
final_prompt = build_prompt_with_memory(new_question, related_memory_docs)
print("注入后送给LLM的完整prompt：")
print(final_prompt,"\n")

answer = llm.invoke(final_prompt)
print("大模型最终回答：",answer.content)