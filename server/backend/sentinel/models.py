"""SENTINEL-OSINT 数据模型

使用 Pydantic 定义所有数据结构，便于 FastAPI 自动校验和文档生成。
"""
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ============================================
# 枚举类型
# ============================================
class TargetType(str, Enum):
    """调查目标类型"""
    PERSON = "person"
    ORGANIZATION = "organization"
    EVENT = "event"
    ASSET = "asset"


class InvestigationStatus(str, Enum):
    """调查状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# ============================================
# 请求/响应模型
# ============================================
class InvestigationRequest(BaseModel):
    """调查请求"""
    query: str = Field(..., description="用户输入的调查查询")
    target_type: TargetType = Field(default=TargetType.PERSON, description="目标类型")
    case_id: str = Field(default="", description="案件 ID（可选）")
    authorized: bool = Field(default=True, description="是否已授权")


class Brief(BaseModel):
    """调查规划摘要"""
    target_type: str = Field(default="person", description="目标类型")
    name: str = Field(default="", description="目标名称")
    aliases: List[str] = Field(default_factory=list, description="已知别名/化名")
    known_clues: Dict[str, Any] = Field(default_factory=dict, description="已知线索")
    coverage_dimensions: List[str] = Field(default_factory=list, description="需要覆盖的维度")
    confidence_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="置信度阈值")


class SubAgentResult(BaseModel):
    """Sub-Agent 执行结果"""
    agent_name: str = Field(..., description="Agent 名称")
    status: str = Field(..., description="执行状态: success/fail/partial")
    summary: str = Field(default="", description="结构化摘要")
    raw_findings: List[Any] = Field(default_factory=list, description="原始发现")
    errors: List[str] = Field(default_factory=list, description="错误信息")
    duration_ms: int = Field(default=0, description="执行耗时（毫秒）")


class InvestigationReport(BaseModel):
    """调查报告"""
    id: str = Field(..., description="调查 ID")
    case_id: str = Field(default="", description="案件 ID")
    query: str = Field(..., description="原始查询")
    brief: Dict[str, Any] = Field(default_factory=dict, description="调查规划")
    sub_results: Dict[str, Any] = Field(default_factory=dict, description="各 Agent 结果")
    reflection: str = Field(default="", description="反思评估")
    final_report: str = Field(default="", description="最终 Markdown 报告")
    status: str = Field(default="pending", description="状态")
    created_at: float = Field(..., description="创建时间戳")
    finished_at: float = Field(default=0, description="完成时间戳")
    duration_ms: int = Field(default=0, description="总耗时（毫秒）")


class AuditEntry(BaseModel):
    """审计日志条目"""
    case_id: str = Field(default="", description="案件 ID")
    actor: str = Field(default="sentinel", description="执行者")
    target_type: str = Field(default="", description="目标类型")
    target_val: str = Field(default="", description="目标值")
    tools_used: List[str] = Field(default_factory=list, description="使用的工具")
    sources_hit: List[str] = Field(default_factory=list, description="命中的数据源")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="置信度")
    created_at: float = Field(..., description="创建时间戳")
