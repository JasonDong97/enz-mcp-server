from typing import Literal

from mcp.server import FastMCP

from miqroenzy.mcp_server.config import MCP_PORT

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
