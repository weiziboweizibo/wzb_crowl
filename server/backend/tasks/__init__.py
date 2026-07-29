"""任务编排模块

提供定时任务编排功能：
  1. 模型通过 create_task 工具创建定时任务（指定时间和内容）
  2. 后台调度器定期扫描到期任务
  3. 到期任务由编排器调用模型执行（独立 messages 数组，上下文隔离）
  4. 执行结果通过 SSE 推送给前端
  5. 前端可查看任务列表、状态、详情

任务状态流转：
  pending（待执行）→ running（执行中）→ succeeded（已完成）/ failed（失败）/ cancelled（已取消）
"""
from .router import router

__all__ = ["router"]
