"""
基于LangGraph函数式API展示了以下特性：
    1.使用task装饰器定义任务节点
        write_essay 模拟生成文章的任务
    2.使用entrypoint装饰器定义工作流入口
        包含终端机制，可以暂停工作流等待外部输入
    3.中断与恢复机制
        使用interrupt暂停工作流
        使用command恢复工作流执行
    4.内存状态保存
        使用inmemorysaver保存工作流的状态
1.启动生成文章任务
2.文章生成后中断工作流，等待人工审核
3.接收人工审核结果
4.根据审核结果继续执行并返回最终的结果
"""

from langgraph.func import entrypoint,task
import time
import uuid
from langgraph.types import interrupt ,Command
from langgraph.checkpoint.memory import InMemorySaver


#1.模拟写文档的任务节点
@task
def write_essay(topic:str)->str:
    print(f"正在生成关于{topic} 的文章....")
    time.sleep(1)
    essay=f"这是一篇关于{topic}的文章内容。文章包括引言、正文和结论等部分。"
    print(f"文章生成完成：{essay}")
    return essay

#2.定义工作流入口带你
@entrypoint(checkpointer=InMemorySaver())
def workflow(topic:str)->dict:
    #执行写文章的子任务 阻塞等待任务完成，拿到文章内容
    essay = write_essay(topic).result()

    #中断工作流，等待人工审核
    is_approved = interrupt({"essay": essay, "action": "请审核这篇文章，通过输入True和False来表示是否批准"})

    return {
        "essay": essay,
        "is_approved": is_approved
    }


#定义主函数
def main():
    print("====== langgraph 函数式API 实例=========")
    thread_id = str(uuid.uuid4())
    config={"configurable":{"thread_id":thread_id}}
    print("工作流线程ID：",thread_id)

    print("====1.开始生成文章：")
    stream_iter = workflow.stream("猫", config)

    #循环遍历流式事件
    for item in stream_iter:
        print("流式输出项：",item)

        #检查是否带有中断信号
        if "__interrupt__" in item:
            print("====工作流中断，等待人工审核==========")
            interrupt_data = item["__interrupt__"][0].value
            print(f"待审核文章：{interrupt_data['essay']}")
            print(f"操作提示：{interrupt_data['action']}")

            print("==========模拟人工审核=============")
            human_review=True

            print(f"审核结果：{'批准' if human_review else '拒绝'}")

            print("========第二阶段  继续工作流执行")
            for resume_itme in workflow.stream(Command(resume=human_review),config):
                print(f"恢复后的历史输出项：{resume_itme}")

if __name__ == '__main__':
    main()