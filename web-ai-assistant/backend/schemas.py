"""请求与响应的数据结构：pydantic 在边界处自动校验（约 15 行）。

绝不信任客户端传来的数据——question 为空或超长时，
FastAPI 会自动返回 422，业务代码根本不会被调用。
"""
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """POST /api/ask 的请求体。"""

    question: str = Field(min_length=1, max_length=2000)


class AskResponse(BaseModel):
    """POST /api/ask 的响应体。"""

    id: int
    question: str
    answer: str
