"""系统提示词模块

从服务器端 data/prompts/ 目录加载：
- IDENTITY.md：身份设定
- NOTES.md：规则与工具说明
- skill/：技能目录（自动生成可用技能列表）

后续 Phase 4 客户端可通过 HTTP 同步这些文件到服务器。
"""
from .system_prompt import (
    build_system_prompt,
    get_system_prompt,
    reload_system_prompt,
    load_skill,
    list_skills,
)

__all__ = [
    "build_system_prompt",
    "get_system_prompt",
    "reload_system_prompt",
    "load_skill",
    "list_skills",
]
