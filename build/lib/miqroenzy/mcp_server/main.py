from miqroenzy.mcp_server.config import MCP_PORT
from miqroenzy.mcp_server.tool.bio import search_ncbi, search_uniprot
from miqroenzy.mcp_server.tool.parse_pdf import parse_pdf
from miqroenzy.mcp_server.tool.python_code import execute_code
from miqroenzy.mcp_server.tool.zeroshot import (
    generate_single_point_mutations,
    esm2_scores,
    progen2_scores,
)


def main():
    from miqroenzy.mcp_server.core import MCPServer

    server = MCPServer(port=MCP_PORT)
    server.add_tool(parse_pdf, "Parsing PDF")
    server.add_tool(execute_code, "Python Code Container")
    server.add_tool(search_uniprot, "UniProt")
    server.add_tool(search_ncbi, "NCBI")
    server.add_tool(generate_single_point_mutations, name="GenerateSinglePointMutations")
    server.add_tool(esm2_scores, name="ESM2")
    server.add_tool(progen2_scores, name="Progen2")

    server.run()


if __name__ == "__main__":
    main()
