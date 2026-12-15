# 需求 验证身份证号 作为路径参数
#要求:第一:必须是18位 第二:不能全是0
import uvicorn
from fastapi import FastAPI,Path
from pydantic import BaseModel, field_validator

app = FastAPI()
#定义模型类，专门用来封装身份数据、做自定义校验
class IdCardModel(BaseModel):
    id_card: str

    @field_validator("id_card")
    def check_id_card(cls,value):
        #1.规则1：判断字符串长度是不是等于18
        if len(value) != 18:
            raise ValueError("身份证必须是18位！！！")
        if value=="000000000000000000":
            raise ValueError("身份证不能全为0！！！")
        return value
#注册get接口
@app.get("/user/{id_card}")
def get_user(id_card:str=Path()):
    #把拿到的路径参数传给IdCardModel 触发我们写好的自定义校验逻辑
    valid_data = IdCardModel(id_card=id_card)
    return {"身份证号":valid_data.id_card}


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)