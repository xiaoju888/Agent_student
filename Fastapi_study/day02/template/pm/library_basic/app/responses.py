from datetime import datetime


def response_data(data=None, message="操作成功"):
    return {
        "server_time": datetime.now().astimezone(),
        "message": message,
        "data": data,
    }
