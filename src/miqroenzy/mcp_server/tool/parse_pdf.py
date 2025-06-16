import json
import tempfile
from datetime import datetime
from hashlib import md5

import requests
from agno.agent import Agent
from agno.document.base import Document
from agno.document.chunking.fixed import FixedSizeChunking
from agno.embedder.ollama import OllamaEmbedder
from agno.knowledge.document import DocumentKnowledgeBase
from agno.models.openai import OpenAILike
from agno.vectordb.pgvector import PgVector
from pydantic import BaseModel, Field

from miqroenzy.mcp_server.config import *
from miqroenzy.mcp_server.config.redis import redis_client
from miqroenzy.mcp_server.utils import oss

DASHSCOPE_BASE_URL = 'https://dashscope.aliyuncs.com/compatible-mode/v1'

CACHE: dict[str, str] = {}


def parse_pdf(file_path: str = Field(..., description="文件路径")) -> str | None:
    log.info(f'接收到PDF文件，MinIO 地址：{file_path}, 即将开始解析...')
    save_path, origin_file_name = download_file(file_path)
    try:
        md5_hex = read_md5_hex(save_path)
        content = read_cache(md5_hex)
        if content:
            log.info(f'PDF文件 {origin_file_name} 已被解析过，直接返回解析结果: \n {content}')
            return content

        parsed_key = md5_hex + ".parsed"

        result_str = read_cache(parsed_key)
        if result_str:
            mineru_result = json.loads(result_str)
        else:
            excute_url = f'{MINERU_SERVER_URL}/execute'
            try:
                log.info(f'开始请求： {excute_url}, 文件： {origin_file_name}, 文件地址：{save_path}')
                with open(save_path, "rb") as file:
                    response = requests.post(excute_url, files={
                        'file': (origin_file_name, file, 'application/octet-stream')
                    })
                save_path.unlink(missing_ok=True)
                log.info(f'请求 {excute_url} 成功， 响应状态：{response.status_code}，响应内容：{response.text}')
            except Exception as e:
                log.error(
                    f'请求 {excute_url} 失败， 响应状态：{response.status_code}，响应内容：{response.text}. error: {e.with_traceback(e.__traceback__)}')

            if response.status_code != 200:
                logging.error(f'请求 {excute_url} 失败， 响应状态：{response.status_code}，响应内容：{response.text}')
                raise Exception(response.text)

            mineru_result = response.json()
            if not mineru_result['success']:
                log.error(f'请求 {excute_url} 失败， 响应状态：{response.status_code}，响应内容：{response.text}')
                raise Exception(mineru_result['解析失败'])

            redis_client.set(parsed_key, json.dumps(mineru_result))

        origin_dict = mineru_result['data']

        log.info(f'开始将原始 dict 优化为段落 dict...')

        parsed_dict = content_list_to_paragraph_dict(origin_dict)

        log.info(f'将原始 dict 转换为段落列表完成，段落数量：{len(parsed_dict)}, 段落 dict: {parsed_dict}')
        # 校验文本，提取关键信息，并 chunck embedding
        log.info(f'开始调用 agent 校验段落是否为 methods 、results and discussion 部分')
        filterd_paragraphs = validate_paragraphs(parsed_dict)

        # 缓存解析内容
        content = '\n'.join(filterd_paragraphs)
        redis_client.set(md5_hex, content)
        CACHE[md5_hex] = content

        log.info(f'段落校验完成，段落数量：{len(filterd_paragraphs)}, 段落列表：{filterd_paragraphs}')
        log.info(f'开始将段落文本存储向量数据库, 段落文本：{filterd_paragraphs}')
        embeding_pagegraphs(origin_file_name, filterd_paragraphs)
        log.info(f'段落文本存储向量数据库完成，缓存完成，段落文本：{filterd_paragraphs}')
    finally:
        save_path.unlink(missing_ok=True)

    return content


def read_cache(md5_hex: str) -> str | None:
    if md5_hex in CACHE:
        return CACHE[md5_hex]
    else:
        value = redis_client.get(md5_hex)
        if isinstance(value, bytes):
            return value.decode('utf-8')
        return value


def read_md5_hex(file_path) -> str:
    md5_hex: str
    m = md5()
    with open(file_path, "rb") as file:
        while chunk := file.read(8192):
            m.update(chunk)
    return m.hexdigest()


def download_file(oss_path: str):
    file_name = Path(oss_path).name
    save_path = Path(tempfile.gettempdir()) / "mcp_server" / datetime.now().strftime('%Y%m%d') / file_name
    stat = oss.download_file(oss_path, save_path)
    origin_file_name = ''
    if stat and stat.metadata:
        origin_file_name = stat.metadata.get('x-amz-meta-file-name', '')
    return save_path, origin_file_name


class ContentValidation(BaseModel):
    is_methods: bool = Field(default=False,
                             description="用户输入的文献段落内容是否在描述实验设计、算法、数据处理流程、工具使用等技术细节？常见的标题有：Methods, Materials and Methods, Experimental Procedures, Methodology, Implementation, Algorithms.")
    is_results_or_discussion: bool = Field(default=False,
                                           description="用户输入的文献段落内容是否在展示实验结果（数据、图表分析）并解释其意义，可能包含与现有研究的对比？常见的标题有：Results, Results and Discussion, Findings, Analysis, Discussion.")


def validate_content(title: str, content: str) -> bool:
    agent = Agent(
        model=OpenAILike(id="qwen-plus",
                         api_key=DASHSCOPE_API_KEY,
                         base_url=DASHSCOPE_BASE_URL),
        instructions=[
            '1. 仔细阅读用户输入的文献段落',
            '2. 根据结构化数据字段要求, 做出相应判断。',
            '3. 必须输出结构化数据，不要输出与结构化数据无关的内容'
        ],
        use_json_mode=True,
        expected_output=ContentValidation().model_dump_json(),
        response_model=ContentValidation,
        retries=3,
        debug_mode=False,
        telemetry=False,

    )
    response = agent.run(content)
    metrics = response.metrics
    content_validation: ContentValidation = response.content

    info = f"此次输入消耗的 Tokens: {metrics['input_tokens']}, 输出消耗的 Tokens: {metrics['output_tokens']}，缓存命中的Tokens: {metrics['cached_tokens']}, 耗时：{metrics['time']}"
    if content_validation is None:
        log.info(f"段落不符合要求，段落标题：{title}, 内容：{content}, {info}")
        is_ok = False
    elif content_validation.is_methods or content_validation.is_results_or_discussion:
        log.info(f"段落符合要求，段落标题：{title}, 内容：{content}, {info}")
        is_ok = True
    else:
        log.info(f"段落不符合要求，段落标题：{title}, 内容：{content}, {info}")
        is_ok = False
    return is_ok


class MainContent(BaseModel):
    methods: str = Field(description="如果用户输入是酶工程相关的文献，请提取可能是 Methods 相关部分的内容，并返回。")
    results_and_discussion: str = Field(
        description="如果用户输入的文章是酶工程相关的文章，请提取可能是 Results and Discussion 相关部分的内容，并返回。")


def agent_fileter(content: str) -> MainContent:
    agent = Agent(
        model=OpenAILike(id="qwen-plus", api_key='sk-0c962e871a764ccdb9de435ef73a7596',
                         base_url='https://dashscope.aliyuncs.com/compatible-mode/v1'),
        instructions=[
            '1. 仔细阅读用户输入的文章',
            '2. 根据结构化数据字段要求，提取对应文章内容，文章内容不要任何改变。',
            '3. 返回结构化数据'
        ],
        response_model=MainContent,
        use_json_mode=True,
        debug_mode=True
    )
    return agent.run(content).content


def validate_paragraphs(paragraph_dict: dict[str, list]):
    filtered_paragraphs = []
    for k in paragraph_dict:
        title = paragraph_dict[k][0]
        paragraph = "\n".join(paragraph_dict[k])

        content_validation = validate_content(title, paragraph)
        if content_validation:
            filtered_paragraphs.append(paragraph)
    return filtered_paragraphs


def json2dict(file_path: str):
    with open(file_path, "r", encoding="utf-8") as json_file:
        content_json = json.loads(json_file.read())
        return content_list_to_paragraph_dict(content_json)


def content_list_to_paragraph_dict(origin_dict: list[dict]) -> dict:
    count = 0
    doc = {}
    title: str | None = None
    for item in origin_dict:
        if "text" not in item:
            continue

        text = item["text"].strip()
        if text == "":
            continue

        if "text_level" in item:
            count += 1
            title = "paragraph_" + str(count)
            doc[title] = [text]
        elif title:
            if len(doc[title]) > 1:
                t = doc[title][1]
                t += "\n" + text
                doc[title][1] = t
            else:
                t = text
                doc[title].append(t)
    return doc


def common_paragraph(file_path) -> list[str]:
    doc = json2dict(file_path)
    pagegraphs = []
    for key in doc:
        text = "\n".join(doc[key])
        pagegraphs.append(text)
    return pagegraphs


def embeding_pagegraphs(file_name: str, pagegraphs: list) -> list[Document]:
    documents: list[Document] = []
    for pagegraph in pagegraphs:
        chunking = FixedSizeChunking(chunk_size=512, overlap=4)
        docs = chunking.chunk(Document(
            content=pagegraph,
            meta_data={
                'file_name': file_name,
                "title": pagegraph.split("\n")[0],
                'user_id': 1,
            }))
        documents.extend(docs)

    for i, doc in enumerate(documents):
        doc.name = f'{file_name}-{i}'

    kb = DocumentKnowledgeBase(
        documents=documents,
        vector_db=PgVector(
            table_name="pdf_documents",
            db_url=PG_VECTOR,
            embedder=OllamaEmbedder(id="bge-large", host=OLLAMA_HOST, dimensions=1024),
        ),
    )
    kb.load()
    return documents


def ybm_pagegraph(file_path) -> list[str]:
    """硬编码 Methods 和 Results and discussion"""
    doc = json2dict(file_path)
    methods = ""
    start = False
    for k in doc:
        title = doc[k][0]
        if "Methods" in title:
            start = True
            methods = title + "\n"
            continue
        if "Data availability" in title:
            break
        if start:
            methods += "\n".join(doc[k])

    result_and_discussion = ""
    for k in doc:
        title = doc[k][0]
        if "Results and discussion" in title:
            result_and_discussion += "\n".join(doc[k])
            break
    return [methods, result_and_discussion]
