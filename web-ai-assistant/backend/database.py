"""SQLite 存储：保存问答历史（约 70 行）。

为什么问答历史要入库：刷新页面、重启服务后记录还在，
而且后端可以把最近几轮历史发给模型，实现"记得上下文"的多轮对话。
"""
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

# 数据库文件就放在 backend 目录下，SQLite 不需要安装数据库软件
DB_PATH = Path(__file__).parent / "qa_history.db"


def get_connection() -> sqlite3.Connection:
    """返回数据库连接；row_factory 让查询结果可以按列名取值。"""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    """启动时建表（已存在则跳过，不会清空数据）。"""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS qa_history (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                question   TEXT NOT NULL,
                answer     TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def save_qa(question: str, answer: str) -> int:
    """保存一轮问答，返回新记录的自增 id。"""
    # 用东八区时间，写进库里的是可直接阅读的字符串
    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO qa_history (question, answer, created_at) VALUES (?, ?, ?)",
            (question, answer, now),
        )
        return cursor.lastrowid


def list_history(limit: int = 20, newest_first: bool = False) -> list[dict]:
    """取最近 limit 条记录。

    默认按时间正序（旧 -> 新）返回，正好可以直接当模型上下文；
    前端展示要最新在最上面时，传 newest_first=True。
    """
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM (SELECT * FROM qa_history ORDER BY id DESC LIMIT ?) ORDER BY id",
            (limit,),
        ).fetchall()
    items = [dict(row) for row in rows]
    if newest_first:
        items.reverse()
    return items


def clear_history() -> None:
    """清空全部问答历史。"""
    with get_connection() as connection:
        connection.execute("DELETE FROM qa_history")
