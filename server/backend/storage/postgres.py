"""PostgreSQL 数据访问层

提供对话历史、用户设置、token 统计的持久化存储。

使用 psycopg2 连接池管理数据库连接。
所有写入操作使用事务，保证原子性。
"""
import json
import time
import threading
import functools
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

from safety import get_logger
from safety.atomic import atomic_write_json
from safety.circuit_breaker import circuit_call, CircuitBreaker

logger = get_logger("storage.postgres")

# 全局连接池
_pool = None
_pool_lock = threading.Lock()

# 断路器
_db_breaker = CircuitBreaker(
    name="postgres",
    failure_threshold=5,
    reset_timeout=60,
)


def _with_db_breaker(func):
    """数据库断路器装饰器：通过 _db_breaker 调用被装饰函数"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return _db_breaker.call(func, *args, **kwargs)
    return wrapper


def _get_pool():
    """获取或创建连接池"""
    global _pool
    with _pool_lock:
        if _pool is None:
            try:
                import psycopg2.pool
                _pool = psycopg2.pool.ThreadedConnectionPool(
                    minconn=2,
                    maxconn=10,
                    dsn=cfg.DATABASE_URL,
                )
                logger.info("[STARTUP] PostgreSQL 连接池已创建")
            except Exception as e:
                logger.error(f"[ERROR] PostgreSQL 连接池创建失败: {e}")
                raise
    return _pool


@contextmanager
def get_conn():
    """获取数据库连接上下文管理器"""
    pool = _get_pool()
    conn = pool.getconn()
    try:
        yield conn
    finally:
        pool.putconn(conn)


def init_db():
    """初始化数据库（执行 schema.sql）"""
    schema_path = Path(__file__).parent / "schema.sql"
    if not schema_path.exists():
        logger.warning(f"schema.sql 不存在: {schema_path}")
        return False

    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                sql = schema_path.read_text(encoding="utf-8")
                cur.execute(sql)
                # 迁移：确保 images 列存在（兼容已部署的旧表）
                try:
                    cur.execute(
                        "ALTER TABLE chat_history ADD COLUMN IF NOT EXISTS images JSONB"
                    )
                except Exception as migrate_err:
                    logger.warning(f"[STARTUP] chat_history.images 列迁移失败: {migrate_err}")
                # 迁移：确保 timeline 列存在（按时间顺序的完整事件流，解决分类存储丢失顺序的问题）
                try:
                    cur.execute(
                        "ALTER TABLE chat_history ADD COLUMN IF NOT EXISTS timeline JSONB"
                    )
                except Exception as migrate_err:
                    logger.warning(f"[STARTUP] chat_history.timeline 列迁移失败: {migrate_err}")
            conn.commit()
        logger.info("[STARTUP] 数据库表初始化完成")
        return True
    except Exception as e:
        logger.error(f"[ERROR] 数据库初始化失败: {e}")
        return False


@_with_db_breaker
def save_chat_message(
    device_id: str,
    role: str,
    content: str,
    thinking: Optional[str] = None,
    tool_calls: Optional[List[Dict]] = None,
    timeline: Optional[List[Dict]] = None,
    images: Optional[List[Dict]] = None,
    tokens_used: Optional[int] = None,
) -> int:
    """保存对话消息到数据库

    Args:
        timeline: 按时间顺序的事件流（thinking/tool/reply 交错）。
                  保留真实顺序，用于历史恢复时还原对话过程。
    """
    message_id = None
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                _ensure_device(cur, device_id)
                cur.execute(
                    """
                    INSERT INTO chat_history
                    (device_id, role, content, thinking, tool_calls, timeline, images, tokens_used, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        device_id,
                        role,
                        content,
                        thinking,
                        json.dumps(tool_calls, ensure_ascii=False) if tool_calls else None,
                        json.dumps(timeline, ensure_ascii=False) if timeline else None,
                        json.dumps(images, ensure_ascii=False) if images else None,
                        tokens_used,
                        int(time.time() * 1000),
                    ),
                )
                message_id = cur.fetchone()[0]
            conn.commit()
        logger.debug(
            f"保存对话消息: device={device_id}, role={role}, images={bool(images)}, "
            f"timeline={len(timeline) if timeline else 0}, id={message_id}"
        )
    except Exception as e:
        logger.error(f"保存对话消息失败: {e}")
        raise
    return message_id


@_with_db_breaker
def get_chat_history(
    device_id: str,
    limit: int = 50,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    """获取对话历史"""
    messages = []
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, role, content, thinking, tool_calls, timeline, images, tokens_used, created_at
                    FROM chat_history
                    WHERE device_id = %s
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (device_id, limit, offset),
                )
                rows = cur.fetchall()
                for row in rows:
                    def _json_or_value(value):
                        if value is None:
                            return None
                        if isinstance(value, str):
                            return json.loads(value)
                        return value

                    messages.append({
                        "id": row[0],
                        "role": row[1],
                        "content": row[2],
                        "thinking": row[3],
                        "tool_calls": _json_or_value(row[4]),
                        "timeline": _json_or_value(row[5]),
                        "images": _json_or_value(row[6]),
                        "tokens_used": row[7],
                        "timestamp": row[8],
                    })
        logger.debug(f"获取对话历史: device={device_id}, count={len(messages)}")
    except Exception as e:
        logger.error(f"获取对话历史失败: {e}")
        raise
    return messages


@_with_db_breaker
def clear_chat_history(device_id: str) -> int:
    """清空指定设备的对话历史"""
    deleted = 0
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM chat_history WHERE device_id = %s",
                    (device_id,),
                )
                deleted = cur.rowcount
            conn.commit()
        logger.info(f"清空对话历史: device={device_id}, deleted={deleted}")
    except Exception as e:
        logger.error(f"清空对话历史失败: {e}")
        raise
    return deleted


@_with_db_breaker
def save_token_usage(
    device_id: str,
    prompt_tokens: int,
    completion_tokens: int,
    model: str,
) -> int:
    """保存 token 使用记录"""
    record_id = None
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                _ensure_device(cur, device_id)
                cur.execute(
                    """
                    INSERT INTO token_usage
                    (device_id, prompt_tokens, completion_tokens, total_tokens, model, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        device_id,
                        prompt_tokens,
                        completion_tokens,
                        prompt_tokens + completion_tokens,
                        model,
                        int(time.time() * 1000),
                    ),
                )
                record_id = cur.fetchone()[0]
            conn.commit()
    except Exception as e:
        logger.error(f"保存 token 使用记录失败: {e}")
        raise
    return record_id


@_with_db_breaker
def get_token_usage_stats(device_id: str) -> Dict[str, Any]:
    """获取 token 使用统计"""
    stats = {"total_prompt": 0, "total_completion": 0, "total_tokens": 0, "count": 0}
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        COALESCE(SUM(prompt_tokens), 0),
                        COALESCE(SUM(completion_tokens), 0),
                        COALESCE(SUM(total_tokens), 0),
                        COUNT(*)
                    FROM token_usage
                    WHERE device_id = %s
                    """,
                    (device_id,),
                )
                row = cur.fetchone()
                if row:
                    stats = {
                        "total_prompt": row[0],
                        "total_completion": row[1],
                        "total_tokens": row[2],
                        "count": row[3],
                    }
    except Exception as e:
        logger.error(f"获取 token 统计失败: {e}")
    return stats


@_with_db_breaker
def save_user_setting(device_id: str, key: str, value: Any) -> bool:
    """保存用户设置"""
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO user_settings (device_id, key, value, updated_at)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (device_id, key)
                    DO UPDATE SET value = EXCLUDED.value, updated_at = EXCLUDED.updated_at
                    """,
                    (device_id, key, json.dumps(value, ensure_ascii=False), int(time.time() * 1000)),
                )
            conn.commit()
        return True
    except Exception as e:
        logger.error(f"保存用户设置失败: {e}")
        raise


@_with_db_breaker
def get_user_settings(device_id: str) -> Dict[str, Any]:
    """获取用户所有设置"""
    settings = {}
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT key, value FROM user_settings WHERE device_id = %s",
                    (device_id,),
                )
                for row in cur.fetchall():
                    settings[row[0]] = json.loads(row[1])
    except Exception as e:
        logger.error(f"获取用户设置失败: {e}")
    return settings


def _ensure_device(cur, device_id: str) -> None:
    """确保 devices 表中存在指定 device_id 的记录（不存在则插入）。"""
    now = int(time.time() * 1000)
    cur.execute(
        """
        INSERT INTO devices (device_id, name, status, created_at, last_seen, metadata)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (device_id) DO UPDATE SET last_seen = EXCLUDED.last_seen
        """,
        (device_id, device_id, "active", now, now, None),
    )


def close_pool():
    """关闭连接池"""
    global _pool
    if _pool:
        _pool.closeall()
        _pool = None
        logger.info("[SHUTDOWN] PostgreSQL 连接池已关闭")


# ============================================
# 任务编排（scheduled_tasks 表）
# ============================================

@_with_db_breaker
def create_task(
    device_id: str,
    task_id: str,
    content: str,
    scheduled_at: int,
    title: Optional[str] = None,
) -> Dict[str, Any]:
    """创建定时任务

    Args:
        device_id: 设备 ID
        task_id: 任务唯一标识（UUID）
        content: 任务内容（到时间后发给模型的指令）
        scheduled_at: 计划执行时间（epoch 毫秒）
        title: 任务标题（可选）

    Returns:
        任务字典
    """
    now = int(time.time() * 1000)
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                _ensure_device(cur, device_id)
                cur.execute(
                    """
                    INSERT INTO scheduled_tasks
                        (task_id, device_id, title, content, scheduled_at, status, created_at)
                    VALUES (%s, %s, %s, %s, %s, 'pending', %s)
                    RETURNING id, task_id, device_id, title, content, scheduled_at, status, result, error, created_at, started_at, finished_at
                    """,
                    (task_id, device_id, title, content, scheduled_at, now),
                )
                row = cur.fetchone()
            conn.commit()
        logger.info(f"[TASK] 创建任务: task_id={task_id}, device={device_id}, "
                    f"title={title}, scheduled_at={scheduled_at}")
        return _row_to_task(row)
    except Exception as e:
        logger.error(f"[TASK] 创建任务失败: {e}")
        raise


@_with_db_breaker
def get_tasks(
    device_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """获取任务列表

    Args:
        device_id: 设备 ID（None 表示所有设备）
        status: 任务状态过滤（None 表示所有状态）
        limit: 返回最大条数

    Returns:
        任务字典列表
    """
    tasks = []
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                query = "SELECT id, task_id, device_id, title, content, scheduled_at, status, result, error, created_at, started_at, finished_at FROM scheduled_tasks"
                conditions = []
                params = []
                if device_id:
                    conditions.append("device_id = %s")
                    params.append(device_id)
                if status:
                    conditions.append("status = %s")
                    params.append(status)
                if conditions:
                    query += " WHERE " + " AND ".join(conditions)
                query += " ORDER BY scheduled_at ASC LIMIT %s"
                params.append(limit)
                cur.execute(query, tuple(params))
                for row in cur.fetchall():
                    tasks.append(_row_to_task(row))
    except Exception as e:
        logger.error(f"[TASK] 获取任务列表失败: {e}")
    return tasks


@_with_db_breaker
def get_pending_tasks(now_ms: Optional[int] = None) -> List[Dict[str, Any]]:
    """获取所有到期待执行的任务（scheduled_at <= now AND status='pending'）

    Args:
        now_ms: 当前时间（epoch 毫秒），None 表示当前时间

    Returns:
        到期任务列表
    """
    now = now_ms or int(time.time() * 1000)
    tasks = []
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, task_id, device_id, title, content, scheduled_at, status, result, error, created_at, started_at, finished_at
                    FROM scheduled_tasks
                    WHERE status = 'pending' AND scheduled_at <= %s
                    ORDER BY scheduled_at ASC
                    """,
                    (now,),
                )
                for row in cur.fetchall():
                    tasks.append(_row_to_task(row))
    except Exception as e:
        logger.error(f"[TASK] 获取到期待执行任务失败: {e}")
    return tasks


@_with_db_breaker
def update_task_status(
    task_id: str,
    status: str,
    result: Optional[str] = None,
    error: Optional[str] = None,
) -> bool:
    """更新任务状态

    Args:
        task_id: 任务 ID
        status: 新状态（pending/running/succeeded/failed/cancelled）
        result: 执行结果（succeeded 时）
        error: 失败原因（failed 时）

    Returns:
        是否更新成功
    """
    now = int(time.time() * 1000)
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                if status == "running":
                    cur.execute(
                        "UPDATE scheduled_tasks SET status = %s, started_at = %s WHERE task_id = %s AND status = 'pending'",
                        (status, now, task_id),
                    )
                elif status in ("succeeded", "failed"):
                    cur.execute(
                        "UPDATE scheduled_tasks SET status = %s, result = %s, error = %s, finished_at = %s WHERE task_id = %s",
                        (status, result, error, now, task_id),
                    )
                elif status == "cancelled":
                    cur.execute(
                        "UPDATE scheduled_tasks SET status = %s, finished_at = %s WHERE task_id = %s",
                        (status, now, task_id),
                    )
                else:
                    cur.execute(
                        "UPDATE scheduled_tasks SET status = %s WHERE task_id = %s",
                        (status, task_id),
                    )
                affected = cur.rowcount
            conn.commit()
        if affected > 0:
            logger.info(f"[TASK] 更新任务状态: task_id={task_id}, status={status}")
            return True
        else:
            logger.warning(f"[TASK] 更新任务状态失败（无匹配行或状态冲突）: task_id={task_id}, status={status}")
            return False
    except Exception as e:
        logger.error(f"[TASK] 更新任务状态失败: {e}")
        raise


@_with_db_breaker
def cancel_task(task_id: str, device_id: str) -> bool:
    """取消任务（只有 pending 状态的任务可以取消）

    Args:
        task_id: 任务 ID
        device_id: 设备 ID（用于权限校验）

    Returns:
        是否取消成功
    """
    now = int(time.time() * 1000)
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE scheduled_tasks SET status = 'cancelled', finished_at = %s WHERE task_id = %s AND device_id = %s AND status = 'pending'",
                    (now, task_id, device_id),
                )
                affected = cur.rowcount
            conn.commit()
        if affected > 0:
            logger.info(f"[TASK] 取消任务: task_id={task_id}, device={device_id}")
            return True
        else:
            logger.warning(f"[TASK] 取消任务失败（无匹配行或状态非 pending）: task_id={task_id}, device={device_id}")
            return False
    except Exception as e:
        logger.error(f"[TASK] 取消任务失败: {e}")
        raise


def _row_to_task(row) -> Dict[str, Any]:
    """将数据库行转换为任务字典"""
    return {
        "id": row[0],
        "task_id": row[1],
        "device_id": row[2],
        "title": row[3],
        "content": row[4],
        "scheduled_at": row[5],
        "status": row[6],
        "result": row[7],
        "error": row[8],
        "created_at": row[9],
        "started_at": row[10],
        "finished_at": row[11],
    }
