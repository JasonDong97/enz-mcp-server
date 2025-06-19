from typing import Literal

from mcp.server import FastMCP

from miqroenzy.mcp_server.config import MCP_PORT
from typing import Literal

from pydantic import BaseModel, Field

ToolType = Literal['text', 'sequence', 'file']


class ToolError(Exception):
    """工具执行错误"""
    def __init__(self, message):
        self.message = message


class MCPServer(FastMCP):
    """MCP 服务器"""

    def __init__(self, port: int = MCP_PORT, debug: bool = True):
        super().__init__("Miqroenzy MCP Server", host="0.0.0.0", port=port, debug=debug)

    def run(self, transport: Literal["stdio", "sse"] = "sse") -> None:
        super().run(transport)




class ToolResult(BaseModel):
    type: ToolType = Field(..., description="工具类型")
    content: str = Field(..., description="原始内容")
    storage_path: str = Field(..., description="存储路径")
    description: str = Field(..., description="结果描述")