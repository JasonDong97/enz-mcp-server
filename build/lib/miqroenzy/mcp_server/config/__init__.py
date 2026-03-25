import logging
import os
from pathlib import Path

from dotenv import load_dotenv

project_dir = Path(__file__).parent.parent


def load_env():
    # 根据环境变量选择配置文件
    env = os.getenv("ENV", "dev")
    if env.lower() == "prod":
        print("加载生产环境配置")
        load_dotenv(project_dir / ".env.prod")
    else:
        print("加载开发环境配置")
        load_dotenv()  # 默认加载 .env


load_env()

logs_dir = Path(os.getenv("DATA_PATH", "/data")).joinpath("/miqroenzy/mcp_server/logs")
logs_dir.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)-20s | %(name)-10s | %(levelname)-5s: %(message)s",
    handlers=[
        logging.FileHandler(logs_dir / "mcp_server.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("MCP Server")

DATA_PATH=os.getenv("DATA_PATH","/data")

MCP_PORT = int(os.getenv("MCP_PORT", "8000"))
PYTHON_CODE_EXECUTOR_URL = os.getenv("PYTHON_CODE_EXECUTOR_URL")
DOCKER_BASE_URL = os.getenv("DOCKER_BASE_URL")
PG_VECTOR = os.getenv("PG_VECTOR")
OLLAMA_HOST = os.getenv("OLLAMA_HOST")

MINERU_IMAGE = "mineru:2.0"
MINERU_SERVER_URL = os.getenv("MINERU_SERVER_URL")

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY")
MINIO_SECURE = os.getenv("MINIO_SECURE", "False") == "True"
BUCKET_NAME = os.getenv("BUCKET_NAME", "enzagent")

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")

ESM2_URL = os.getenv("ESM2_URL")
PROGEN2_URL = os.getenv("PROGEN2_URL")
SAPROT_URL = os.getenv("SAPROT_URL")
PROSST_URL = os.getenv("PROSST_URL")
