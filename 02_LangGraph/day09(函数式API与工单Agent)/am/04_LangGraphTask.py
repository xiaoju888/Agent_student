from langgraph.func import entrypoint,task
import time


#1.定义task装饰器，把普通函数标记为可以并发调度的子任务
@task
def slow_computation(params:list):

    print("任务：slow_computation 开始执行")
    time.sleep(3)
    res = sum(params)
    print(f"任务：slow_computation 执行完成，结果：{res}")
    return res

#2.乘法耗时子任务
@task
def slow_mul(a,b):
    print("任务：slow_mul 开始执行")
    time.sleep(2)
    res = a * b
    print(f"任务：slow_mul 执行完成，结果：{res}")
    return res

#3.使用entrypoint装饰器，创建整个应用的顶层入口工作流
@entrypoint()
def work_flow(input_data):
    print("====工作流开始运行-=----")
    #调用被task装饰的函数
    fut1 = slow_computation([10, 20, 30])
    fut2 = slow_mul(6, 8)

    sum_result = fut1.result()
    mul_result = fut2.result()

    #使用两个任务运算得到的真实数值 进行加法汇总
    final_answer = sum_result + mul_result

    print(f"汇总最终结果：{sum_result} + {mul_result} = {final_answer}")
    return final_answer

if __name__ == '__main__':
    output = work_flow.invoke({})
    print("最终对外返回：",output)
