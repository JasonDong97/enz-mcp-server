import requests
from pydantic import BaseModel, Field

from miqroenzy.mcp_server.config import PYTHON_CODE_EXECUTOR_URL


class CodeParam(BaseModel):
    python_file_name: str = Field(..., description="Python 脚本文件名")
    python_file_content: str = Field(..., description="Python 脚本代码内容")


class CodeResult(BaseModel):
    status: str = Field(..., description="执行状态")
    output: str = Field(..., description="执行结果")
    error: str = Field(..., description="执行错误信息")
    return_code: int = Field(..., description="返回码")
    timeout: bool = Field(..., description="是否超时")


def execute_code(python_file_name=Field(..., description="Python 脚本文件名"),
                 python_file_content: str = Field(..., description="Python 脚本代码内容"),
                 ) -> str:
    """执行 python 代码"""
    # Simulate code execution
    url = PYTHON_CODE_EXECUTOR_URL + "/submit_code"

    response = requests.post(url, json={
        "python_file_name": python_file_name,
        "python_file_content": python_file_content,
    })
    data = response.json()
    if data['status'] == 'success':
        return data['output']
    else:
        if 'error' in data:
            raise Exception(data['error'] + f', exit: {data["return_code"]}')
        else:
            raise Exception(f'执行失败，exit: {data["return_code"]}')
