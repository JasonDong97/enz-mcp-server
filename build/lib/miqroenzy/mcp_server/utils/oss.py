from io import BytesIO
from uuid import uuid4

from fastapi import UploadFile
from minio import Minio
from minio.error import S3Error

from miqroenzy.mcp_server.config import *
from datetime import datetime
# MinIO 配置

# 桶名称（需符合 MinIO 命名规则）
BUCKET_NAME = os.getenv("BUCKET_NAME", "enzagent")

# 初始化 MinIO 客户端
client = Minio(
    MINIO_ENDPOINT,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=MINIO_SECURE,
)


def create_bucket_if_not_exists(bucket_name):
    """如果 Bucket 不存在则自动创建"""
    if not client.bucket_exists(bucket_name):
        client.make_bucket(bucket_name)
        print(f"Bucket '{bucket_name}' 创建成功！")
    else:
        print(f"Bucket '{bucket_name}' 已存在。")


def upload_file(file_path, biz_type: str = "common") -> str:
    """上传文件到 MinIO

    Args:
        file_path (str): 文件路径

    Retuns:
        str: 返回上传后的文件路径,格式为：<bucket_name>/<object_name>
    """

    bucket_name = BUCKET_NAME
    object_name = convert_oss_name(file_path,biz_type)

    create_bucket_if_not_exists(bucket_name)
    try:
        client.fput_object(bucket_name, object_name, file_path)
        print(f"文件 '{file_path}' 上传成功！对象名：{object_name}")
    except S3Error as e:
        print(f"上传失败：{e}")

    return bucket_name + "/" + object_name


def convert_oss_name(file_path, biz_type):
    file_name = Path(file_path).name
    time_format = datetime.now().strftime("%Y%m%d")
    return f"{biz_type}/{time_format}/{file_name}"
    
    
    

def upload(file: UploadFile, file_name: str) -> str:
    """上传文件到 MinIO

    Args:
        data (str): 二进制数据

    Retuns:
        str: 返回上传后的文件路径,格式为：<bucket_name>/<object_name>
    """

    bucket_name = BUCKET_NAME
    object_name = str(uuid4()) + "/" + file_name

    create_bucket_if_not_exists(bucket_name)
    try:
        client.put_object(bucket_name, object_name, file.file, length=file.size)
        print(f"文件 '{file_name}' 上传成功！对象名：{object_name}")
    except S3Error as e:
        print(f"上传失败：{e}")

    return bucket_name + "/" + object_name


def download_file(object_path: str, save_path):
    """
    从 MinIO 下载文件

    :param object_path: 对象存储路径
    :param save_path: 本地保存路径
    """
    bucket_name = object_path.split("/")[0]
    object_name = "/".join(object_path.split("/")[1:])
    # 检查 Bucket 是否存在
    if not client.bucket_exists(bucket_name):
        print(f"Bucket '{bucket_name}' 不存在！")
        return

    # 下载文件
    client.fget_object(bucket_name, object_name, save_path)
    stat = client.stat_object(bucket_name, object_name)
    log.info(f"文件 '{object_name}' 下载成功！保存路径：{save_path}")
    return stat


def download_in_memory(object_path: str) -> bytes:
    """
    从 MinIO 下载文件到内存
    :param object_name: MinIO 中的文件名
    :param bucket_name: 桶名称
    """
    bucket_name = object_path.split("/")[0]
    object_name = "/".join(object_path.split("/")[1:])
    try:
        # 检查 Bucket 是否存在
        if not client.bucket_exists(bucket_name):
            print(f"Bucket '{bucket_name}' 不存在！")
            return

        # 下载文件
        data = client.get_object(bucket_name, object_name)
        return data.read()
    except S3Error as e:
        print(f"下载失败：{e}")


def upload_str(content: str, file_name: str):
    bucket_name = BUCKET_NAME
    object_name = str(uuid4()) + "/" + file_name

    create_bucket_if_not_exists(bucket_name)
    content_bytes = content.encode("utf-8")
    data = BytesIO(content_bytes)
    length = len(content_bytes)
    # 上传对象
    client.put_object(bucket_name, object_name, data, length, content_type="text/plain")
    log.info(f"成功上传对象 {object_name} 到存储桶 {bucket_name}")
    return bucket_name + "/" + object_name
