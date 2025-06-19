# MCP Server

A simple MCP server for MiqroEnzy.

## 目录结构
```
├─src
│  └─miqroenzy
│      └─mcp_server
│          ├─config
│          ├─core
│          ├─domain
│          ├─tool
│          └─utils
└─tests
```


## 安装依赖

```bash
pip install --upgrade pip setuptools wheel
pip install -e .
```

## 启动
```bash
python -c "from miqroenzy.mcp_server.main import main; main()" 
```

**PS**:
删除缓存
```bash
python -c "import shutil, pathlib; [shutil.rmtree(p) for p in pathlib.Path('.').rglob('__pycache__') if p.is_dir()]"
```