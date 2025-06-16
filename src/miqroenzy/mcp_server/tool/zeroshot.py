from miqroenzy.mcp_server.config import log

def esm2(sequence: str, mutation: str):
    log.info(f'接收到序列：{sequence}, 变异：{mutation}')