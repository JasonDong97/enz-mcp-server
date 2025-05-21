from typing import Any

from pydantic import BaseModel, Field
import requests

from config import PYTHON_CODE_EXECUTOR_URL


class CodeParam(BaseModel):
    python_file_name: str = Field(..., description="Python 脚本文件名")
    python_file_content: str = Field(..., description="Python 脚本代码内容")


class CodeResult(BaseModel):
    status: str = Field(..., description="执行状态")
    output: str = Field(..., description="执行结果")
    error: str = Field(..., description="执行错误信息")
    return_code: int = Field(..., description="返回码")
    timeout: bool = Field(..., description="是否超时")


def execute_code(python_file_name, python_file_content) -> dict[str, Any]:
    # Simulate code execution
    url = PYTHON_CODE_EXECUTOR_URL + "/submit_code"

    response = requests.post(url, json={
        "python_file_name": python_file_name,
        "python_file_content": python_file_content,
    })
    return response.json()


if __name__ == "__main__":
    result = execute_code(python_file_name="test.py", python_file_content="print('Hello, World!')")
    print(result)
