import asyncio
from unittest import TestCase

from mcp import ListToolsResult
from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from pydantic import BaseModel

# sse_url = 'http://localhost:8999/sse'
sse_url = 'http://localhost:8000/sse'

class CallResult(BaseModel):
    success: bool
    content: str


async def list_tools():
    async with sse_client(url=sse_url) as (r, w):
        async with ClientSession(r, w) as session:
            await session.initialize()
            tools: ListToolsResult = await session.list_tools()
            for tool in tools.model_dump()['tools']:
                print(tool)


async def call_tool(name: str, inputs: dict):
    async with sse_client(url=sse_url) as (r, w):
        async with ClientSession(r, w) as session:
            await session.initialize()
            result = await session.call_tool(name, inputs)
            text = result.content[0].text
            # print(text)
            return CallResult(success=not result.isError, content=text)


class Test(TestCase):

    def test_list_tools(self):
        asyncio.run(list_tools())

    def test_uniprot(self):
        result = asyncio.run(call_tool("UniProt", inputs={
            "protien_id": "P03023"
        }))
        print(result.content)
        assert result.success

    def test_ncbi(self):
        result = asyncio.run(call_tool("NCBI", inputs={
            "protein_id": "P03023"
        }))
        print(result.content)
        assert result.success

    def test_python_code_1(self):
        """测试自定义代码， 正常测试"""
        result = asyncio.run(call_tool("Python Code Container", inputs={
            "python_file_name": "test.py",
            "python_file_content": "print('Hello world!')",
        }))
        print(result.content)
        assert result.success

    def test_python_code_2(self):
        """测试自定义代码, 异常测试"""
        result = asyncio.run(call_tool("Python Code Container", inputs={
            "python_file_name": "test.py",
            "python_file_content": "raise Exception('test')",
        }))
        print(result.content)
        assert result.success
        
    def test_single_muations(self):
        result = asyncio.run(call_tool("单点突变",{
            "sequence":"MDIQKRVSDMEPKTKKQRSLYIPYAGPVLLEFPLLNKGSAFSMEERRNFNLLGLLPEVVETIEEQAERAWIQYQGFKTEIDKHIYLRNIQDTNETLFYRLVNNHLDEMMPVIYTPTVGAACERFSEIYRRSRGVFISYQNRHNMDDILQNVPNHNIKVIVVTDGERILGLGDQGIGGMGIPIGKLSLYTACGGISPAYTLPVVLDVGTNNQQLLNDPLYMGWRNPRITDDEYYEFVDEFIQAVKQRWPDVLLQFEDFAQKNAMPLLNRYRNEICSFNDDIQGTAAVTVGTLIAASRAAGGQLSEKKIVFLGAGSAGCGIAEMIISQTQREGLSEEAARQKVFMVDRFGLLTDKMPNLLPFQTKLVQKRENLSDWDTDSDVLSLLDVVRNVKPDILIGVSGQTGLFTEEIIREMHKHCPRPIVMPLSNPTSRVEATPQDIIAWTEGNALVATGSPFNPVVWKDKIYPIAQCNNAFIFPGIGLGVIASGASRITDEMLMSASETLAQYSPLVLNGEGMVLPELKDIQKVSRAIAFAVGKMAQQQGVAVKTSAEALQQAIDDNFWQAEYRDYRRTSI"
        }))
        print(result.content)
        assert result.success
    
        
        
if __name__ == '__main__' :
    test = Test()
    # test.test_single_muations()
    test.test_list_tools()
    
