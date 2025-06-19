from miqroenzy.mcp_server.config import *
from pydantic import Field
from datetime import datetime
from snowflake import SnowflakeGenerator
from miqroenzy.mcp_server.utils import oss
from miqroenzy.mcp_server.core import ToolResult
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

def esm2_scores(single_point_mutations_csv_path: str = Field(...,description="单点突变 csv 文件路径")):
    
    dir_path = _get_dir_path("esm2")
    save_path = f"{dir_path}/{Path(single_point_mutations_csv_path).name}"
    oss.download_file(single_point_mutations_csv_path, save_path)
    
    df = pd.read_csv(save_path)
    mutations = [eval(df['mutations'][0])]
    sequence = df['sequence'][0]
    print(sequence)
    print(mutations)
    
    
    response = requests.post(f"{ESM2_URL}/esm2/compute_scores", json={
        "wt_sequence": sequence,
        "mutations": mutations
    })
    if response.status_code == 200:
        json_data = response.json()
        print(json_data)
    
    
    
    
if __name__ == '__main__' :
    import json
    # result = generate_single_point_mutations("MDIQKRVSDMEPKTKKQRSLYIPYAGPVLLEFPLLNKGSAFSMEERRNFNLLGLLPEVVETIEEQAERAWIQYQGFKTEIDKHIYLRNIQDTNETLFYRLVNNHLDEMMPVIYTPTVGAACERFSEIYRRSRGVFISYQNRHNMDDILQNVPNHNIKVIVVTDGERILGLGDQGIGGMGIPIGKLSLYTACGGISPAYTLPVVLDVGTNNQQLLNDPLYMGWRNPRITDDEYYEFVDEFIQAVKQRWPDVLLQFEDFAQKNAMPLLNRYRNEICSFNDDIQGTAAVTVGTLIAASRAAGGQLSEKKIVFLGAGSAGCGIAEMIISQTQREGLSEEAARQKVFMVDRFGLLTDKMPNLLPFQTKLVQKRENLSDWDTDSDVLSLLDVVRNVKPDILIGVSGQTGLFTEEIIREMHKHCPRPIVMPLSNPTSRVEATPQDIIAWTEGNALVATGSPFNPVVWKDKIYPIAQCNNAFIFPGIGLGVIASGASRITDEMLMSASETLAQYSPLVLNGEGMVLPELKDIQKVSRAIAFAVGKMAQQQGVAVKTSAEALQQAIDDNFWQAEYRDYRRTSI")
    
    # oss_path = json.loads(result)['content']
    esm2_scores("enz-agent/single_point_mutations/20250619/7341399301681053697.csv")
    