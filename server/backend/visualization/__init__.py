"""可视化模块

提供模型工作过程的可视化 API：
  - 全局事件总线：接收主 Agent 和子 Agent 的所有事件
  - 节点图谱管理：维护主 Agent 节点和工具调用分支节点
  - SSE 实时推送：将事件流式推送到可视化页面
  - 清空功能：重置图谱（删除除主节点外的所有节点）

节点类型：
  - main_agent: 主 Agent 节点（与用户直接交互）
  - sub_agent: 子 Agent 节点（由父 Agent 创建）
  - tool: 工具调用节点（如 web_search、claude_code 等）

节点状态：
  - running: 正在执行（高亮显示）
  - done: 已完成（灰色显示，保留生命周期信息）
  - error: 执行失败（红色显示）
"""
from .event_bus import visualization_bus
from .router import router

__all__ = ["visualization_bus", "router"]
