"""提示词管理路由（FastAPI APIRouter）

端点：
  GET  /prompts/skills         — 列出服务器当前所有 skill 文件
  POST /prompts/skills/sync    — 客户端上传本地 skill 文件并同步到服务器
  POST /prompts/reload         — 重新加载系统提示词（IDENTITY/NOTES/skill 目录）

设计目的：
  客户端（Electron）启动聊天窗口时自动调用 /prompts/skills/sync，
  把本地 legacy/skill/*.md 上传到服务器 data/prompts/skill/ 目录，
  保证服务器后端始终使用最新的 skill 提示词，无需手动 scp 上传。

路径基于 __file__ 计算，迁移到其他位置也能正常运行。
"""
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

from safety import get_logger
from .system_prompt import (
    _SKILL_DIR,
    _IDENTITY_PATH,
    _NOTES_PATH,
    list_skills,
    reload_system_prompt,
)

logger = get_logger("prompts.router")

router = APIRouter()


# ============================================
# 请求 / 响应模型
# ============================================
class SkillFile(BaseModel):
    """单个 skill 文件"""
    name: str          # 技能名（文件名，不含 .md 后缀）
    content: str       # 技能文件完整内容
    mtime: float = 0   # 客户端文件的修改时间戳（秒）


class SyncSkillsRequest(BaseModel):
    """同步 skill 文件请求（扩展支持 IDENTITY.md 和 NOTES.md）"""
    skills: List[SkillFile]
    replace_all: bool = False  # True=删除服务器上客户端未上传的 skill 文件
    identity_content: Optional[str] = None   # IDENTITY.md 完整内容（可选）
    notes_content: Optional[str] = None      # NOTES.md 完整内容（可选）


class SyncSkillsResponse(BaseModel):
    """同步 skill 文件响应"""
    status: str
    uploaded: int
    skipped: int
    deleted: int
    total: int
    message: str
    skills: List[Dict[str, Any]]
    identity_synced: bool = False   # IDENTITY.md 是否已同步
    notes_synced: bool = False      # NOTES.md 是否已同步


# ============================================
# 工具函数
# ============================================
def _safe_skill_name(name: str) -> str:
    """安全化技能名：只取文件名部分，防止路径穿越。

    Args:
        name: 客户端传来的技能名

    Returns:
        安全化后的技能名（不含路径分隔符）
    """
    if not name:
        return ""
    # 只取文件名部分（去除可能的路径前缀），去除 .md 后缀
    safe = Path(name).name
    if safe.lower().endswith(".md"):
        safe = safe[:-3]
    return safe


# ============================================
# 端点实现
# ============================================
@router.get("/skills")
async def list_skills_endpoint(request: Request):
    """列出服务器当前所有 skill 文件。

    返回每个 skill 的名称、文件大小、最后修改时间。
    """
    try:
        skills = list_skills()
        result = []
        for s in skills:
            try:
                stat = Path(s["path"]).stat()
                mtime = stat.st_mtime
                size = stat.st_size
            except Exception:
                mtime = 0
                size = 0
            result.append({
                "name": s["name"],
                "filename": s["filename"],
                "size": size,
                "mtime": mtime,
            })
        logger.info(f"[prompts/skills] 列出 {len(result)} 个 skill 文件")
        return {"status": "ok", "count": len(result), "skills": result}
    except Exception as e:
        logger.error(f"[prompts/skills] 列出失败: {type(e).__name__}: {e}")
        raise HTTPException(500, f"列出 skill 失败: {e}")


@router.post("/skills/sync")
async def sync_skills_endpoint(req: SyncSkillsRequest, request: Request):
    """接收客户端上传的 skill 文件，保存到服务器 data/prompts/skill/ 目录。

    流程：
        1. 确保 skill 目录存在
        2. 对每个上传的 skill 文件：
           - 比较内容哈希，相同则跳过
           - 不同则写入文件
        3. 若 replace_all=True，删除客户端未上传的 skill 文件
        4. 重新加载系统提示词缓存

    日志：详细记录每个 skill 的上传/跳过/删除情况
    """
    start_time = time.time()
    device_id = request.headers.get("X-Device-Id", "default")
    logger.info(
        f"[prompts/skills/sync] 收到同步请求: device={device_id}, "
        f"skills={len(req.skills)}, replace_all={req.replace_all}"
    )

    try:
        # 确保 skill 目录存在
        _SKILL_DIR.mkdir(parents=True, exist_ok=True)

        uploaded = 0
        skipped = 0
        uploaded_names = []

        # 同步 IDENTITY.md（如果客户端提供了内容）
        identity_synced = False
        if req.identity_content is not None:
            try:
                _IDENTITY_PATH.parent.mkdir(parents=True, exist_ok=True)
                existing = ""
                if _IDENTITY_PATH.exists():
                    existing = _IDENTITY_PATH.read_text(encoding="utf-8")
                if existing == req.identity_content:
                    logger.info("[prompts/skills/sync] IDENTITY.md 内容相同，跳过")
                else:
                    _IDENTITY_PATH.write_text(req.identity_content, encoding="utf-8")
                    identity_synced = True
                    logger.info(
                        f"[prompts/skills/sync] IDENTITY.md 已同步: "
                        f"{len(req.identity_content)} 字节"
                    )
            except Exception as e:
                logger.error(
                    f"[prompts/skills/sync] IDENTITY.md 同步失败: "
                    f"{type(e).__name__}: {e}"
                )

        # 同步 NOTES.md（如果客户端提供了内容）
        notes_synced = False
        if req.notes_content is not None:
            try:
                _NOTES_PATH.parent.mkdir(parents=True, exist_ok=True)
                existing = ""
                if _NOTES_PATH.exists():
                    existing = _NOTES_PATH.read_text(encoding="utf-8")
                if existing == req.notes_content:
                    logger.info("[prompts/skills/sync] NOTES.md 内容相同，跳过")
                else:
                    _NOTES_PATH.write_text(req.notes_content, encoding="utf-8")
                    notes_synced = True
                    logger.info(
                        f"[prompts/skills/sync] NOTES.md 已同步: "
                        f"{len(req.notes_content)} 字节"
                    )
            except Exception as e:
                logger.error(
                    f"[prompts/skills/sync] NOTES.md 同步失败: "
                    f"{type(e).__name__}: {e}"
                )

        # 处理每个上传的 skill 文件
        for skill in req.skills:
            safe_name = _safe_skill_name(skill.name)
            if not safe_name:
                logger.warning(f"[prompts/skills/sync] 跳过空技能名")
                continue

            target_path = _SKILL_DIR / f"{safe_name}.md"

            # 比较内容：相同则跳过，避免不必要的写入
            try:
                if target_path.exists():
                    existing = target_path.read_text(encoding="utf-8")
                    if existing == skill.content:
                        skipped += 1
                        logger.debug(f"[prompts/skills/sync] 跳过（内容相同）: {safe_name}")
                        continue
            except Exception as e:
                logger.warning(
                    f"[prompts/skills/sync] 读取现有文件失败，将覆盖: "
                    f"{safe_name}, {type(e).__name__}: {e}"
                )

            # 写入新内容
            try:
                target_path.write_text(skill.content, encoding="utf-8")
                uploaded += 1
                uploaded_names.append(safe_name)
                logger.info(
                    f"[prompts/skills/sync] 上传成功: {safe_name}, "
                    f"大小={len(skill.content)}字节"
                )
            except Exception as e:
                logger.error(
                    f"[prompts/skills/sync] 上传失败: {safe_name}, "
                    f"{type(e).__name__}: {e}"
                )

        # 处理 replace_all：删除客户端未上传的 skill 文件
        deleted = 0
        if req.replace_all:
            client_names = {_safe_skill_name(s.name) for s in req.skills}
            for f in _SKILL_DIR.glob("*.md"):
                if f.stem not in client_names:
                    try:
                        f.unlink()
                        deleted += 1
                        logger.info(
                            f"[prompts/skills/sync] 删除（客户端未上传）: {f.stem}"
                        )
                    except Exception as e:
                        logger.warning(
                            f"[prompts/skills/sync] 删除失败: {f.stem}, "
                            f"{type(e).__name__}: {e}"
                        )

        # 重新加载系统提示词缓存
        try:
            reload_system_prompt()
            logger.info("[prompts/skills/sync] 系统提示词缓存已刷新")
        except Exception as e:
            logger.warning(
                f"[prompts/skills/sync] 刷新系统提示词缓存失败: "
                f"{type(e).__name__}: {e}"
            )

        # 获取最终 skill 列表
        final_skills = list_skills()
        elapsed = (time.time() - start_time) * 1000
        logger.info(
            f"[prompts/skills/sync] 同步完成: device={device_id}, "
            f"uploaded={uploaded}, skipped={skipped}, deleted={deleted}, "
            f"total={len(final_skills)}, 耗时={elapsed:.1f}ms"
        )

        return SyncSkillsResponse(
            status="ok",
            uploaded=uploaded,
            skipped=skipped,
            deleted=deleted,
            total=len(final_skills),
            message=f"同步完成: 上传 {uploaded}, 跳过 {skipped}, 删除 {deleted}, IDENTITY={'是' if identity_synced else '否'}, NOTES={'是' if notes_synced else '否'}",
            skills=[{"name": s["name"], "filename": s["filename"]} for s in final_skills],
            identity_synced=identity_synced,
            notes_synced=notes_synced,
        ).dict()

    except Exception as e:
        logger.error(
            f"[prompts/skills/sync] 同步失败: device={device_id}, "
            f"{type(e).__name__}: {e}"
        )
        raise HTTPException(500, f"同步 skill 失败: {e}")


@router.post("/reload")
async def reload_prompts_endpoint(request: Request):
    """重新加载系统提示词（IDENTITY.md + NOTES.md + skill 目录）。

    当客户端修改了 IDENTITY.md 或 NOTES.md 后调用此端点刷新服务器缓存。
    """
    try:
        device_id = request.headers.get("X-Device-Id", "default")
        prompt = reload_system_prompt()
        logger.info(
            f"[prompts/reload] 系统提示词已重新加载: device={device_id}, "
            f"长度={len(prompt)}字"
        )
        return {
            "status": "ok",
            "message": "系统提示词已重新加载",
            "prompt_length": len(prompt),
        }
    except Exception as e:
        logger.error(f"[prompts/reload] 重新加载失败: {type(e).__name__}: {e}")
        raise HTTPException(500, f"重新加载失败: {e}")
