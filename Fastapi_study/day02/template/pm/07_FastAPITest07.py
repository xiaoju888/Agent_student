"""
FastAPI上传文件，要用到File 和uploadFile

"""

from fastapi import File, UploadFile,FastAPI,HTTPException
from tornado.gen import with_timeout

app = FastAPI()


#注册一个post请求接口 文件上传一般都用post
# @app.post("/uploadFile")
# async def upload_file(file: UploadFile = File(...)):
#     return {
#         "文件名：":file.filename,
#         "文件类型：":file.content_type,
#         "文件大小：":file.size,
#         "文件本身数据流：":file.file
#     }

#读取文件中的内容
#两种方式：1.读成字节、适合图片、压缩包这类二进制文件  2.读文本，适合txt
# @app.post("/uploadFile")
# async def upload_file(file: UploadFile = File(...)):
#     content = await file.read()
#
#     return {
#         "文件名：":file.filename,
#         "文件大小：":len(content)
#     }

#案例3：读取内容 保存到本地
# @app.post("/uploadFile")
# async def upload_file(file: UploadFile = File(...)):
#     data = await file.read()
#     with open(file.filename,"wb") as f:
#         f.write(data)
#     return {"msg":"文件保存成功！！！","name":file.filename}

#多文件上传：
# @app.post("/upload-many")
# async def upload_many(files: list[UploadFile] = File(...)):
#     result = []
#     for f in files:
#         data = await f.read()
#         with open(f.filename, "wb") as fq:
#             fq.write(data)
#         result.append(f.filename)
#     return {"msg":"多个文件上传成功！！","file_list":result}


#限制文件
#需求：只允许jpg、png 并且文件不能超过2MB
@app.post("/upload-image")
async def upload_image(file: UploadFile = File(...)):
    allow_type=["image/jpeg","image/png"]
    if file.content_type not in allow_type:
        raise HTTPException(status_code=400,detail="只允许上传：jpg、png图片")
    content = await file.read()
    if len(content) > 2*1024*1024:
        raise HTTPException(status_code=400,detail="文件不能超过2MB")

    with open(file.filename,"wb") as f:
        f.write(content)
    return {"msg":"图片上传成功！！！！"}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)