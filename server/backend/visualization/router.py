"""可视化 API 路由

端点：
  GET  /visualization/graph       - 获取当前图谱状态
  GET  /visualization/events      - SSE 实时事件流
  GET  /visualization/node/{id}   - 获取节点详细信息
  POST /visualization/clear       - 清空图谱（保留主 Agent 节点）
"""
import asyncio
import json
from typing import Any, Dict

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse, JSONResponse

from safety import get_logger
from .event_bus import visualization_bus

logger = get_logger("visualization.router")

router = APIRouter(prefix="/visualization", tags=["visualization"])


@router.get("/graph")
async def get_graph():
    """获取当前图谱状态

    返回：
      {
        "nodes": [{...}],  # 所有节点
        "edges": [{"from": "...", "to": "..."}],  # 所有边
        "main_agent_id": "main-agent"
      }
    """
    return JSONResponse(visualization_bus.get_graph())


@router.get("/events")
async def events_stream(request: Request):
    """SSE 实时事件流

    推送事件类型：
      - node_added: 新节点添加
      - node_updated: 节点属性更新
      - node_completed: 节点完成
      - graph_cleared: 图谱已清空
    """
    # 确保主 Agent 节点存在
    visualization_bus.ensure_main_agent()

    queue = await visualization_bus.subscribe()

    async def event_generator():
        try:
            # 先发送当前图谱快照
            graph = visualization_bus.get_graph()
            yield f"data: {json.dumps({'type': 'snapshot', 'graph': graph}, ensure_ascii=False)}\n\n"

            # 持续推送事件
            while True:
                # 检查客户端是否断开
                if await request.is_disconnected():
                    break

                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                except asyncio.TimeoutError:
                    # 发送心跳保持连接
                    yield f"data: {json.dumps({'type': 'heartbeat'}, ensure_ascii=False)}\n\n"
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"[visualization/events] SSE 错误: {type(e).__name__}: {e}")
        finally:
            visualization_bus.unsubscribe(queue)
            logger.info("[visualization/events] SSE 连接已关闭")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/node/{node_id}")
async def get_node_detail(node_id: str):
    """获取节点详细信息

    返回节点的完整状态，包括：
      - 基本信息：id, type, name, status, start_time, end_time
      - 任务内容：task, args
      - 模型信息：model, token_speed, context_usage
      - 内容：thinking, reply, tools_used
      - 错误信息：error
    """
    node = visualization_bus.get_node_detail(node_id)
    if node is None:
        return JSONResponse({"error": f"节点 {node_id} 不存在"}, status_code=404)
    return JSONResponse(node)


@router.post("/clear")
async def clear_graph():
    """清空图谱（保留主 Agent 节点）

    删除除主 Agent 节点外的所有节点，从头开始绘制。
    类似删除记忆功能。
    """
    visualization_bus.clear()
    return JSONResponse({"status": "ok", "message": "图谱已清空，保留主 Agent 节点"})
