FROM ubuntu:22.04
WORKDIR /app
COPY src ./src
COPY pyproject.toml .
COPY .env.prod ./.env

RUN sed -i 's@//.*archive.ubuntu.com@//mirrors.ustc.edu.cn@g' /etc/apt/sources.list
RUN apt update && apt install -y python3 python3-pip python-is-python3 git vim

# 使用本镜像站来升级 pip
RUN pip install -i https://mirrors.ustc.edu.cn/pypi/simple pip -U && \
    pip config set global.index-url https://mirrors.ustc.edu.cn/pypi/simple

RUN pip install --upgrade pip setuptools wheel && \
    pip install -e . --no-cache 

ENTRYPOINT [ "python", "src/miqroenzy/mcp_server/main.py" ]