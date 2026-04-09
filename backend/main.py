from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware
import os
import uvicorn
import cv2
import numpy as np
from typing import List
from algorithm import process_meteorite_image

app = FastAPI(title="陨石切片图像处理系统")

# 1. 配置 CORS (仅用于本地开发时前端请求后端，Docker部署后不需要)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. 算法 API 接口
@app.post("/api/process")
async def upload_and_process(files: List[UploadFile] = File(...)):
    """
    上传多张图片
    接收前端上传的图片，调用算法，返回处理后的图片二进制流
    并在 Header 中附带分析数据 JSON。
    """
    try:
        image_list = []

        # 1. 循环处理上传的文件列表
        for file in files:
            file_bytes = await file.read()
            # 将二进制流解码为 OpenCV 图像对象 (ndarray)
            nparr = np.frombuffer(file_bytes, np.uint8)
            img_np = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if img_np is not None:
                image_list.append(img_np)

        if not image_list:
            raise HTTPException(status_code=400, detail="No valid images uploaded")

        # 此时的 result 是一个字典：{"images": {...}, "analysis_data": {...}}
        result = process_meteorite_image(image_list)

        if not result or "images" not in result:
            raise HTTPException(status_code=500, detail="算法处理异常，未生成结果")

        # 3. 直接返回字典
        # FastAPI 会自动将其转换为 JSON 格式，Content-Type 自动设为 application/json
        return result

    except Exception as e:
        # 打印错误日志方便排查
        print(f"Error during processing: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服务器内部错误: {str(e)}")

# 3. 托管 React 静态文件
if os.path.exists("static"):
    # 【改动 1】：将挂载点从 "/static" 改为 "/"
    # 这样浏览器请求 /assets/xxx.js 时，FastAPI 就会去 static/assets/ 目录下找
    app.mount("/assets", StaticFiles(directory="static/assets"), name="assets")

    # 【改动 2】：首页路由显式返回 index.html
    @app.get("/")
    async def read_index():
        return FileResponse("static/index.html")

    # 【改动 3】：全路径捕获（处理前端路由刷新问题）
    # 注意：这个路由必须放在所有 API 和静态资源挂载之后
    @app.get("/{full_path:path}")
    async def serve_react_app(full_path: str):
        # 如果请求的是 api，则不走这里（防止覆盖 API 报错）
        if full_path.startswith("api"):
            raise HTTPException(status_code=404)
        return FileResponse("static/index.html")

if __name__ == "__main__":
    # 本地开发时可以使用 python main.py 启动
    uvicorn.run(app, host="0.0.0.0", port=8001)