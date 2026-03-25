from miqroenzy.mcp_server.config import *
from pydantic import Field
from datetime import datetime
from snowflake import SnowflakeGenerator
from miqroenzy.mcp_server.utils import oss
from miqroenzy.mcp_server.core import ToolError, ToolResult
import pandas as pd
import time
import requests

project_data_dir = DATA_PATH + "/mcp_server"


def _get_dir_path(dir_type: str):
    dir_path = f"{project_data_dir}/{dir_type}/{datetime.now().strftime('%Y%m%d')}"
    os.makedirs(dir_path, exist_ok=True)
    return dir_path


def generate_single_point_mutations(
    sequence: str = Field(..., description="蛋白序列")
) -> str:
    """生成所有可能的单点突变"""

    start_time = time.time()
    task_id = str(SnowflakeGenerator(0).__next__())

    log.info(f"任务id:{task_id}, 正在生成所有可能的单点突变，当前序列：{sequence}")

    amino_acids = "ACDEFGHIKLMNPQRSTVWY"
    mutations = [
        (pos, sequence[pos], aa)
        for pos in range(len(sequence))
        for aa in amino_acids
        if aa != sequence[pos]
    ]

    df = pd.DataFrame({"sequence": sequence, "mutations": mutations})

    biz_type = "single_point_mutations"
    dir_path = _get_dir_path(biz_type)
    csv_path = f"{dir_path}/{task_id}.csv"
    df.to_csv(csv_path)

    oss_csv_path = oss.upload_file(csv_path, biz_type)
    end_time = time.time()

    log.info(
        f"任务id:{task_id}, 生成所有可能突变序列数量为：{len(mutations)}, 用时：{end_time - start_time: .2f}s, 数据已上传 OSS: {oss_csv_path}"
    )
    return ToolResult(
        type="file",
        content=oss_csv_path,
        storage_path=oss_csv_path,
        description="单点突变 csv 数据文件",
    ).model_dump_json()


def _get_task_id() -> str:
    return f"{SnowflakeGenerator(0).__next__()}"


def esm2_scores(
    single_point_mutations_csv_path: str = Field(
        ..., description="单点突变 csv 文件路径"
    )
):
    """ESM2 突变预测"""
    return request_compute_scores("ESM2", ESM2_URL, single_point_mutations_csv_path)


def download_file(url, file_path) -> str:
    response = requests.get(url, {"file_path": file_path})
    if response.status_code == 200:
        dir_path = _get_dir_path("download")
        local_file_path = f"{dir_path}/{Path(file_path).name}"
        with open(local_file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    f.flush()
        return local_file_path


def extract_sequence_mutations(csv_path: str):
    dir_path = _get_dir_path("download")
    save_path = f"{dir_path}/{Path(csv_path).name}"
    oss.download_file(csv_path, save_path)

    df = pd.read_csv(save_path)
    mutations = [eval(df["mutations"][0])]
    sequence = df["sequence"][0]
    return sequence, mutations


def progen2_scores(single_point_mutations_csv_path: str):
    """ProGen2 突变预测"""
    return request_compute_scores(
        "ProGen2", PROGEN2_URL, single_point_mutations_csv_path
    )


def request_compute_scores(task_name, url, csv_path) -> ToolResult:

    # compute_scores_url = f"{PROGEN2_URL}/compute_results"
    task_id = _get_task_id()

    sequence, mutations = extract_sequence_mutations(csv_path)
    log.info(f"任务id: {task_id}, 即将请求 {task_name} 进行模型预测...")

    response = requests.post(
        f"{url}/compute_scores",
        json={"wt_sequence": sequence, "mutations": mutations},
    )

    if response.status_code == 200:
        json_data = response.json()
        log.info(f"任务 id: {task_id}, {task_name} 接口 {response.url} 计算完成，结果：{json_data}")
        if json_data["code"] == 200:
            csv_path = json_data["data"]["output"]
            local_file_path = download_file(f"{url}/download", csv_path)
            if os.path.exists(local_file_path):
                oss_file_path = oss.upload_file(local_file_path, "esm2")
                return ToolResult(
                    type="file",
                    content=oss_file_path,
                    description=f"{task_name} 突变预测结果 CSV 文件",
                    storage_path=oss_file_path,
                )
    else:
        raise ToolError(
            f"任务id:{task_id}, 请求 {task_name} 接口 {response.url} 响应异常，异常状态码为：{response.status_code}, 响应内容：{response.text}"
        )
