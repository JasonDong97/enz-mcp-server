from Bio import Entrez, SeqIO
from pydantic import Field

from miqroenzy.mcp_server.core import ToolError
from miqroenzy.mcp_server.core import ToolResult
from miqroenzy.mcp_server.utils import oss


def search_ncbi(protein_id: str = Field(..., description="蛋白质 id")) -> str:
    """从 NCBI 数据库中查询蛋白质序列信息。"""
    if not protein_id:
        raise ValueError("查询字符串不能为空")

    # 通过 Entrez.efetch 获取序列数据
    handle = Entrez.efetch(
        db="protein",  # 数据库为蛋白质
        id=protein_id,  # 目标登录号
        rettype="fasta",  # 返回格式为FASTA
        retmode="text"  # 返回模式为文本
    )

    # 读取并解析返回的序列记录
    record = SeqIO.read(handle, "fasta")

    # 输出序列信息
    fasta = f">>{record.description}\n{record.seq}"
    oss_path = oss.upload_str(fasta, f"{protein_id}.fasta")
    return ToolResult(content=fasta, type='sequence', storage_path=oss_path, description=f"{protein_id} fasta 序列").model_dump_json()


def search_uniprot(protien_id: str = Field(..., description="蛋白质 id")) -> str:
    """从 UniProt 数据库中查询蛋白质信息。"""
    raise ToolError("UniProt 数据库查询功能暂未实现")


def get_protien_structure(protein_id: str = Field(..., description="蛋白质 id")) -> str:
    """获取蛋白质结构信息。"""
    raise ToolError("蛋白质结构信息查询功能暂未实现")