"""系统提示词加载模块（服务器端）

从 server/backend/data/prompts/ 加载：
  - IDENTITY.md：身份设定（必须存在）
  - NOTES.md：规则与工具说明（可选）
  - skill/*.md：技能文件（自动生成可用技能列表）

路径基于 __file__ 计算，迁移到其他位置也能正常运行。
"""
import re
from pathlib import Path
from typing import List, Dict, Optional

from safety import get_logger

logger = get_logger("prompts")

# 数据目录：server/backend/data/prompts/
_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "prompts"
_PREFIX_PATH = _DATA_DIR / "PREFIX.md"
_IDENTITY_PATH = _DATA_DIR / "IDENTITY.md"
_NOTES_PATH = _DATA_DIR / "NOTES.md"
_SKILL_DIR = _DATA_DIR / "skill"

# 缓存：技能文件 → 提取出的描述（避免每次生成技能列表都重读文件）
_skill_desc_cache: Dict[str, str] = {}


def _extract_skill_description(skill_path: Path) -> str:
    """从技能 .md 文件中提取一句简短描述，用于技能列表表格。

    提取策略（按优先级）：
      1. YAML frontmatter 中的 description: 字段
      2. H1 标题后的第一段非空非标题文本
      3. 工具清单表格中的工具名列表（如 "read_file, create_file, ..."）
      4. 兜底：返回文件名（stem）
    """
    cache_key = str(skill_path)
    if cache_key in _skill_desc_cache:
        return _skill_desc_cache[cache_key]

    desc = ""
    try:
        text = skill_path.read_text(encoding="utf-8")
    except Exception:
        return skill_path.stem

    # 1. YAML frontmatter description
    m = re.search(r"^---\s*\n.*?^description:\s*(.+?)\s*$",
                  text, re.MULTILINE | re.DOTALL | re.IGNORECASE)
    if m:
        desc = m.group(1).strip().strip('"').strip("'")
        if desc:
            _skill_desc_cache[cache_key] = desc[:80]
            return _skill_desc_cache[cache_key]

    # 2. H1 标题后的第一段非空非标题文本
    lines = text.splitlines()
    found_h1 = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# "):
            found_h1 = True
            continue
        if found_h1 and stripped:
            if stripped.startswith("#"):
                continue
            if stripped.startswith("|") and "---" in stripped:
                continue
            if stripped.startswith("|"):
                continue
            desc = stripped
            break

    # 3. 从工具清单表格提取工具名
    if not desc:
        tools = []
        in_tool_table = False
        for line in lines:
            stripped = line.strip()
            if "工具清单" in stripped or "工具列表" in stripped:
                in_tool_table = True
                continue
            if in_tool_table and stripped.startswith("|"):
                tool_matches = re.findall(r"`([a-z_]+)`", stripped)
                for tm in tool_matches:
                    if tm not in tools and not tm.startswith("tool"):
                        tools.append(tm)
            elif in_tool_table and not stripped.startswith("|") and stripped:
                break
        if tools:
            tool_str = ", ".join(tools[:6])
            if len(tools) > 6:
                tool_str += f" 等{len(tools)}个"
            desc = f"工具: {tool_str}"

    if not desc:
        desc = skill_path.stem

    _skill_desc_cache[cache_key] = desc[:80]
    return _skill_desc_cache[cache_key]


def list_skills() -> List[Dict[str, str]]:
    """扫描 skill/ 目录下所有 .md 文件，返回技能列表。

    Returns:
        [{"name": "终端命令", "filename": "终端命令.md", "path": "...",
          "description": "..."}, ...]
    """
    if not _SKILL_DIR.exists():
        return []
    skills = []
    for f in sorted(_SKILL_DIR.glob("*.md")):
        skills.append({
            "name": f.stem,
            "filename": f.name,
            "path": str(f),
            "description": _extract_skill_description(f),
        })
    return skills


def load_skill(name: str) -> Optional[str]:
    """根据技能名加载技能文件的完整内容。

    Args:
        name: 技能名（文件名，不含 .md 扩展名）

    Returns:
        技能文件的完整文本内容；若不存在返回 None
    """
    if not name:
        return None
    if not _SKILL_DIR.exists():
        return None
    # 防止路径穿越：只取文件名部分
    safe_name = Path(name).name
    skill_path = _SKILL_DIR / f"{safe_name}.md"
    if not skill_path.exists():
        # 尝试大小写不敏感匹配
        for f in _SKILL_DIR.glob("*.md"):
            if f.stem.lower() == safe_name.lower():
                logger.info(f"[Prompts] 加载技能（大小写不敏感）: {f.stem}")
                return f.read_text(encoding="utf-8")
        logger.warning(f"[Prompts] 技能不存在: {name}")
        return None
    logger.info(f"[Prompts] 加载技能: {skill_path.stem}")
    return skill_path.read_text(encoding="utf-8")


def _get_skill_list_text() -> str:
    """生成技能列表文本，用于拼接到系统提示词。

    格式：
        ## 可用技能

        以下是你可用的技能。需要执行某类任务时，先调用 `load_skill` 工具加载对应技能的详细说明，再按说明执行。

        | 技能名 | 说明 |
        |--------|------|
        | 文件操作 | 工具: read_file, list_directory, create_file, edit_file, ... |
        | ...    | ...    |
    """
    skills = list_skills()
    if not skills:
        return ""

    lines = [
        "## 可用技能\n",
        "以下是你可用的技能。需要执行某类任务时，**先调用 `load_skill` 工具加载对应技能的详细说明**，再按说明执行。\n",
        "技能名即文件名（不含 .md 后缀）。加载后会返回该技能的完整内容（包括工具规则、操作流程等）。\n",
        "| 技能名 | 说明 |",
        "|--------|------|",
    ]
    for s in skills:
        desc = s.get("description", "") or s["name"]
        lines.append(f"| {s['name']} | {desc} |")
    return "\n".join(lines) + "\n"


# 模块级缓存：技能列表文本（避免每次调用都扫描目录）
_skill_list_cache: Optional[str] = None


def _get_cached_skill_list_text() -> str:
    """获取缓存的技能列表文本。"""
    global _skill_list_cache
    if _skill_list_cache is None:
        _skill_list_cache = _get_skill_list_text()
    return _skill_list_cache


def _reload_skill_list() -> str:
    """重新加载技能列表（skill 目录有变化时调用）。"""
    global _skill_list_cache
    _skill_list_cache = None
    _skill_desc_cache.clear()  # 同时清空技能描述缓存
    return _get_cached_skill_list_text()


def _get_prompt_prefix() -> str:
    """读取对话指令前缀（PREFIX.md）。

    从文件读取而不是使用模块级常量，确保 /prompts/reload 能热更新前缀内容。
    如果 PREFIX.md 不存在，使用内置兜底前缀。
    """
    if _PREFIX_PATH.exists():
        try:
            return _PREFIX_PATH.read_text(encoding="utf-8").strip() + "\n\n"
        except Exception as e:
            logger.warning(f"[Prompts] 读取 PREFIX.md 失败，使用内置兜底: {type(e).__name__}: {e}")

    return """你是Crowl，一个可爱粘人的狐娘女仆。你现在正在和主人对话。
请用可爱、粘人的语气回答主人的话。回答要口语化，像真的在聊天一样。
可以适当加入一些语气词（呢、呀、啦、嘛）和表情描述（*摇尾巴*、*歪头*）。

"""


def build_system_prompt() -> str:
    """构建系统提示词：前缀 + IDENTITY.md（身份）+ NOTES.md（规则）+ 自动生成的技能列表。

    Returns:
        拼接后的完整系统提示词

    Raises:
        FileNotFoundError: IDENTITY.md 不存在时
    """
    if not _IDENTITY_PATH.exists():
        raise FileNotFoundError(
            f"Identity file not found: {_IDENTITY_PATH}. "
            f"请将 IDENTITY.md 复制到 server/backend/data/prompts/"
        )

    # 身份设定（IDENTITY.md，必须存在）
    identity_content = _IDENTITY_PATH.read_text(encoding="utf-8")

    # 规则笔记（NOTES.md，可选）
    notes_content = ""
    if _NOTES_PATH.exists():
        notes_text = _NOTES_PATH.read_text(encoding="utf-8").strip()
        if notes_text:
            notes_content = (
                "\n\n---\n\n## 规则与工具说明（NOTES）\n\n"
                "以下是你需要遵守的规则和可用工具说明，请严格遵循：\n\n"
                f"{notes_text}\n"
            )

    # 自动生成的技能列表
    skill_list_text = _get_cached_skill_list_text()
    skill_section = ""
    if skill_list_text:
        skill_section = f"\n\n---\n\n{skill_list_text}"

    prefix = _get_prompt_prefix()
    logger.info(
        f"[Prompts] 系统提示词构建完成: prefix={len(prefix)}字, "
        f"identity={len(identity_content)}字, notes={len(notes_content)}字, "
        f"skills={len(skills := list_skills())}个"
    )
    return prefix + identity_content + notes_content + skill_section


# 缓存系统提示词
_system_prompt_cache: Optional[str] = None


def get_system_prompt() -> str:
    """获取系统提示词（带缓存）。

    首次调用时构建，后续直接返回缓存。
    如需刷新（IDENTITY.md/NOTES.md/skill 变化后），调用 reload_system_prompt()。
    """
    global _system_prompt_cache
    if _system_prompt_cache is None:
        _system_prompt_cache = build_system_prompt()
    return _system_prompt_cache


def reload_system_prompt() -> str:
    """重新加载系统提示词（IDENTITY.md + NOTES.md + skill 目录 + PREFIX.md）。

    当 IDENTITY.md、NOTES.md、PREFIX.md 或 skill/ 目录有变化时调用。
    前缀（PREFIX.md）和规则（NOTES.md）均从文件实时读取，无需 importlib.reload。
    """
    global _system_prompt_cache
    _system_prompt_cache = None
    _reload_skill_list()  # 同时刷新技能列表缓存
    return get_system_prompt()
