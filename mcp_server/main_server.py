import json

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from config import *
from service import bio_service
from service import parse_pdf_service
from service import python_code_execute_client

mcp = FastMCP(name="EnzAgent", host="0.0.0.0", port=MCP_PORT, debug=True)


@mcp.tool(name="Parsing PDF")
async def parse_pdf(file_path: str = Field(description="文件路径")) -> str:
    """解析 PDF 文件，将 PDF 文件内容转化为文本，并提取文献中的 Methods 部分和 Results and discussion"""
    return parse_pdf_service.parse_pdf(file_path)

@mcp.tool(name="Python Code Container")
async def execute_python_code(python_file_name: str = Field(..., description="Python 脚本文件名"),
                              python_file_content: str = Field(..., description="Python 脚本代码内容")

                              ) -> str:
    """执行 Python 代码。"""
    result = python_code_execute_client.execute_code(python_file_name, python_file_content)
    return json.dumps(result, ensure_ascii=False)


class MCPToolRunError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


@mcp.tool(name="UniProt")
async def search_uniprot(query: str = Field(description="查询参数")) -> str:
    """从 UniProt 数据库中查询蛋白质序列信息。"""
    if not query:
        raise ValueError("查询字符串不能为空")
    raise NotImplementedError("Not Implemented")


@mcp.tool(name="NCBI")
async def search_ncbi(protein_id: str = Field(description="要查询的蛋白质登录号")) -> str:
    """从 NCBI 数据库中查询蛋白质序列信息。"""
    return bio_service.search_ncbi(protein_id)

if __name__ == "__main__":
    mcp.run(transport="sse")
