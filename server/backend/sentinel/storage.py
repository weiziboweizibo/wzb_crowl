"""SENTINEL-OSINT SQLite 存储

使用标准库 sqlite3，WAL 模式，每次调用创建新连接（线程安全）。
与服务器端 memory/ 模块的存储模式保持一致。
"""
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import config as _config


def _get_db() -> sqlite3.Connection:
    """获取数据库连接（自动建表，WAL 模式）

    每次调用创建新连接，避免多线程共享连接问题。
    动态读取 config.SENTINEL_DB_PATH，便于测试时替换路径。
    """
    db_path = _config.SENTINEL_DB_PATH
    # 确保父目录存在
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    # WAL 模式提升并发读性能
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    _init_schema(conn)
    return conn


def _init_schema(conn: sqlite3.Connection) -> None:
    """初始化表结构"""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS investigations (
            id TEXT PRIMARY KEY,
            case_id TEXT,
            query TEXT,
            brief_json TEXT,
            sub_results_json TEXT,
            reflection TEXT,
            report_md TEXT,
            status TEXT,
            created_at REAL,
            finished_at REAL,
            duration_ms INTEGER
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT,
            actor TEXT,
            target_type TEXT,
            target_val TEXT,
            tools_used TEXT,
            sources_hit TEXT,
            confidence REAL,
            created_at REAL
        );

        CREATE INDEX IF NOT EXISTS idx_inv_case_id ON investigations(case_id);
        CREATE INDEX IF NOT EXISTS idx_inv_created ON investigations(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_audit_case_id ON audit_logs(case_id);
        """
    )
    conn.commit()


# ============================================
# 调查记录 CRUD
# ============================================
def save_investigation(report: Dict[str, Any]) -> None:
    """保存调查结果

    复杂字段（brief, sub_results）通过 JSON 序列化存储。
    """
    conn = _get_db()
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO investigations
                (id, case_id, query, brief_json, sub_results_json, reflection,
                 report_md, status, created_at, finished_at, duration_ms)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.get("id", ""),
                report.get("case_id", ""),
                report.get("query", ""),
                json.dumps(report.get("brief", {}), ensure_ascii=False),
                json.dumps(report.get("sub_results", {}), ensure_ascii=False),
                report.get("reflection", ""),
                report.get("final_report", ""),
                report.get("status", "pending"),
                float(report.get("created_at", time.time())),
                float(report.get("finished_at", 0)),
                int(report.get("duration_ms", 0)),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_investigation(inv_id: str) -> Optional[Dict[str, Any]]:
    """获取单条调查记录"""
    conn = _get_db()
    try:
        row = conn.execute(
            "SELECT * FROM investigations WHERE id = ?",
            (inv_id,),
        ).fetchone()
        if row is None:
            return None
        return _row_to_investigation(row)
    finally:
        conn.close()


def list_investigations(limit: int = 20) -> List[Dict[str, Any]]:
    """列出最近的调查记录"""
    conn = _get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM investigations ORDER BY created_at DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [_row_to_investigation(r) for r in rows]
    finally:
        conn.close()


def _row_to_investigation(row: sqlite3.Row) -> Dict[str, Any]:
    """将数据库行转换为调查字典"""
    return {
        "id": row["id"],
        "case_id": row["case_id"],
        "query": row["query"],
        "brief": json.loads(row["brief_json"] or "{}"),
        "sub_results": json.loads(row["sub_results_json"] or "{}"),
        "reflection": row["reflection"] or "",
        "final_report": row["report_md"] or "",
        "status": row["status"],
        "created_at": row["created_at"],
        "finished_at": row["finished_at"],
        "duration_ms": row["duration_ms"],
    }


# ============================================
# 审计日志
# ============================================
def save_audit(entry: Dict[str, Any]) -> None:
    """保存审计日志条目"""
    conn = _get_db()
    try:
        conn.execute(
            """
            INSERT INTO audit_logs
                (case_id, actor, target_type, target_val,
                 tools_used, sources_hit, confidence, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("case_id", ""),
                entry.get("actor", "sentinel"),
                entry.get("target_type", ""),
                entry.get("target_val", ""),
                json.dumps(entry.get("tools_used", []), ensure_ascii=False),
                json.dumps(entry.get("sources_hit", []), ensure_ascii=False),
                float(entry.get("confidence", 0.0)),
                float(entry.get("created_at", time.time())),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def list_audit_logs(case_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    """列出指定案件的审计日志"""
    conn = _get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM audit_logs WHERE case_id = ? ORDER BY created_at DESC LIMIT ?",
            (case_id, int(limit)),
        ).fetchall()
        results = []
        for row in rows:
            results.append({
                "id": row["id"],
                "case_id": row["case_id"],
                "actor": row["actor"],
                "target_type": row["target_type"],
                "target_val": row["target_val"],
                "tools_used": json.loads(row["tools_used"] or "[]"),
                "sources_hit": json.loads(row["sources_hit"] or "[]"),
                "confidence": row["confidence"],
                "created_at": row["created_at"],
            })
        return results
    finally:
        conn.close()
