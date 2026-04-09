# ==========================================
# 阶段一：构建 React 前端
# ==========================================
FROM node:22-alpine AS frontend-builder

# 设置工作目录
WORKDIR /app/frontend

# 先拷贝 package.json 并安装依赖（利用 Docker 缓存）
COPY frontend/package*.json ./
RUN npm install

# 拷贝前端所有源代码
COPY frontend/ .

# 运行 Vite 打包命令，生成 dist/ 文件夹
RUN npm run build


# ==========================================
# 阶段二：构建 Python 后端并集成前端静态文件
# ==========================================
FROM python:3.10-slim

RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources || \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list

# 安装 OpenCV 运行所需的最小化系统动态库
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /app/backend

# 先拷贝 Python 依赖清单并安装
COPY ./requirements.txt .

RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
RUN pip install --no-cache-dir -r requirements.txt

# --- 关键：从上一个 Node 阶段拷贝 React 编译好的静态文件 ---
# Vite 默认生成的目录名是 dist，如果用 create-react-app 则是 build
# 我们将其拷贝并重命名为 static，这对应了 FastAPI 中挂载的目录
COPY --from=frontend-builder /app/frontend/dist ./static

# 拷贝后端所有代码
COPY backend/ .

# 暴露 FastAPI 的运行端口
EXPOSE 8001

# 启动服务
# 注意：这里我们直接启动 uvicorn。在生产环境中，通常推荐在 uvicorn 前面加一个 Gunicorn 进程管理器
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]