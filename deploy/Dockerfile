# eshop-analyst 服务器镜像：FastAPI 服务（sqlite 模式，无 PG/Qdrant/torch）
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# apt 用阿里云镜像（服务器在阿里云，Debian 官方源极慢）。
# python:3.11-slim 是 Debian 13 trixie，源为 deb822 格式（/etc/apt/sources.list.d/debian.sources）。
# 中文字体两种都装：
#   fonts-noto-cjk    → matplotlib（CFF 轮廓，fontTools 支持）
#   fonts-wqy-microhei → reportlab PDF（TrueType 轮廓，reportlab 仅支持 glyf）
RUN sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends fonts-noto-cjk fonts-wqy-microhei \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-server.txt .
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements-server.txt

WORKDIR /app
COPY . .

EXPOSE 8076
# 单 worker 必须：import_stream.py 用内存 _TASKS dict 存 SSE 导入进度
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8076", "--workers", "1"]
