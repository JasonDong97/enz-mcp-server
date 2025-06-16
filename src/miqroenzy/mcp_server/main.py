from miqroenzy.mcp_server.config import MCP_PORT
from miqroenzy.mcp_server.tool.bio import search_ncbi, search_uniprot
from miqroenzy.mcp_server.tool.parse_pdf import parse_pdf
from miqroenzy.mcp_server.tool.python_code import execute_code


def main():
    from miqroenzy.mcp_server.core import MCPServer
    server = MCPServer(port=MCP_PORT)
    server.add_tool(parse_pdf, "Parsing PDF", description="解析 PDF 文件，提取关键信息，存储向量数据库")
    server.add_tool(execute_code, "Python Code Container", description="执行 Python 代码")
    # server.add_tool(xxx,name='单点突变', description='')
    server.add_tool(search_uniprot, "UniProt")
    server.add_tool(search_ncbi, "NCBI")

    server.run()


if __name__ == '__main__':
    main()
