"""网页 AI 问答助手 —— FastAPI 后端入口（约 100 行）。

职责：只做「HTTP <-> Python」的翻译——解析请求、调用 AI 层、
存取历史、托管前端页面。不含 AI 细节（在 ai/llm.py），也不含页面。

接口清单：
- GET    /               前端页面
- GET    /static/*       前端静态资源（css/js）
- GET    /api/health     健康检查
- POST   /api/ask        提问：调 AI -> 存 SQLite -> 返回答案
- GET    /api/history    最近问答历史
- DELETE /api/history    清空历史

启动命令（在项目根目录执行）：uvicorn backend.main:app --reload
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ai.llm import LLMConfigError, LLMError, ask, check_config
from backend.database import clear_history, init_db, list_history, save_qa
from backend.schemas import AskRequest, AskResponse

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时：建表 + 检查 AI 配置。

    没配密钥时不让服务直接挂掉——页面和历史接口仍可用（方便演示），
    只是提问接口会返回 503 和明确提示；配好 Key 后重启即可。
    """
    init_db()
    try:
        check_config()
        print("[启动] AI 配置检查通过")
    except LLMConfigError as exc:
        print(f"[启动警告] {exc}；页面与历史接口可用，提问接口暂不可用")
    yield


app = FastAPI(title="网页 AI 问答助手", lifespan=lifespan)


@app.get("/api/health")
def health() -> dict:
    """健康检查：用于确认服务是否正常启动。"""
    return {"status": "ok"}


@app.post("/api/ask", response_model=AskResponse)
def ask_ai(payload: AskRequest) -> AskResponse:
    """提问接口：这是整个应用的主链路。

    数据流：前端问题 -> pydantic 校验 -> 带历史调 AI -> 存 SQLite -> 返回。
    """
    try:
        # list_history(6)：把最近几轮问答带给模型，让它"记得"上下文
        answer = ask(payload.question, history=list_history(limit=6))
    except LLMConfigError as exc:
        # 503：服务没配置好，属于"暂时不可用"
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMError as exc:
        # 502：上游（模型服务）出了问题
        raise HTTPException(status_code=502, detail=str(exc))
    qa_id = save_qa(payload.question, answer)
    return AskResponse(id=qa_id, question=payload.question, answer=answer)


@app.get("/api/history")
def get_history() -> dict:
    """返回最近的问答历史，最新的一条在最前面（方便页面展示）。"""
    return {"items": list_history(limit=20, newest_first=True)}


@app.delete("/api/history", status_code=204)
def delete_history() -> None:
    """清空历史；204 表示"成功且无内容返回"。"""
    clear_history()


# ===== 前端页面托管（同源，无需 CORS） =====
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")
