from typing import Literal

from pydantic import BaseModel, Field

ToolType = Literal['text', 'sequence']


class ToolResult(BaseModel):
    type: ToolType = Field(..., description="工具类型")
    content: str = Field(..., description="原始内容")
    storage_path: str = Field(..., description="存储路径")
