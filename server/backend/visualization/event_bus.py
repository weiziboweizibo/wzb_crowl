"""可视化事件总线和节点图谱管理

全局单例 visualization_bus 负责接收所有 Agent 事件，维护节点图谱，
并通过 asyncio.Queue 将事件推送到所有订阅的 SSE 客户端。

事件来源：
  1. 主 Agent：chat/router.py 的 chat_action 端点
  2. 子 Agent：sub_agent/runner.py 的 event_callback
  3. 工具调用：通过事件中的 tool_start/tool_result 事件

节点图谱结构：
  nodes: Dict[node_id, {
      "id": str,
      "type": "main_agent" | "sub_agent" | "tool",
      "name": str,  # 显示名称
      "parent_id": Optional[str],  # 父节点 ID
      "status": "running" | "done" | "error",
      "start_time": float,
      "end_time": Optional[float],
      "task": str,  # 任务内容（sub_agent/工具的参数摘要）
      "model": Optional[str],  # 使用的模型（sub_agent 才有）
      "thinking": str,  # 累积的思考内容
      "reply": str,  # 累积的回复内容
      "tools_used": List[str],  # 调用过的工具列表
      "token_speed": Optional[float],  # token/秒
      "context_usage": Optional[float],  # 上下文占用
      "error": Optional[str],  # 错误信息
      "depth": int,  # 递归深度（主 Agent=0, 子 Agent=1+）
  }]
  edges: List[{"from": str, "to": str}]
"""
import asyncio
import json
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

from safety import get_logger

logger = get_logger("visualization")


class VisualizationBus:
    """可视化事件总线和节点图谱管理器（全局单例）"""

    def __init__(self):
        self._lock = threading.RLock()
        self._nodes: Dict[str, Dict[str, Any]] = {}
        self._edges: List[Dict[str, str]] = []
        self._subscribers: List[asyncio.Queue] = []
        self._main_agent_id: Optional[str] = None
        self._current_main_tool: Optional[str] = None  # 当前主 Agent 正在调用的工具
        self._tool_node_map: Dict[str, str] = {}  # tool_call_id -> node_id
        logger.info("[visualization] 事件总线已初始化")

    def _now(self) -> float:
        return time.time()

    def _format_time(self, ts: float) -> str:
        """格式化时间戳为可读字符串"""
        from datetime import datetime
        return datetime.fromtimestamp(ts).strftime("%H:%M:%S.%f")[:-3]

    def ensure_main_agent(self) -> str:
        """确保主 Agent 节点存在，返回节点 ID"""
        with self._lock:
            if self._main_agent_id and self._main_agent_id in self._nodes:
                return self._main_agent_id
            node_id = "main-agent"
            self._nodes[node_id] = {
                "id": node_id,
                "type": "main_agent",
                "name": "主 Agent",
                "parent_id": None,
                "status": "running",
                "start_time": self._now(),
                "end_time": None,
                "task": "与用户直接交互",
                "model": None,
                "thinking": "",
                "reply": "",
                "tools_used": [],
                "token_speed": None,
                "context_usage": None,
                "error": None,
                "depth": 0,
            }
            self._main_agent_id = node_id
            logger.info(f"[visualization] 主 Agent 节点已创建: {node_id}")
            self._broadcast({
                "type": "node_added",
                "node": self._nodes[node_id],
            })
            return node_id

    def add_tool_node(
        self,
        parent_id: str,
        tool_name: str,
        tool_args: Optional[Dict[str, Any]] = None,
        agent_id: Optional[str] = None,
    ) -> str:
        """添加工具调用节点"""
        with self._lock:
            # 如果是 sub_agent，使用传入的 agent_id 作为节点 ID
            if tool_name == "sub_agent":
                if agent_id:
                    node_id = f"sub-agent-{agent_id[:8]}"
                else:
                    node_id = f"sub-agent-{uuid.uuid4().hex[:8]}"
                node_type = "sub_agent"
                # 提取任务摘要
                task_summary = ""
                if tool_args:
                    task_summary = str(tool_args.get("task", ""))[:200]
                model_name = tool_args.get("model", "qwen3.6") if tool_args else "qwen3.6"
                display_name = f"子 Agent ({model_name})"
            else:
                node_id = f"tool-{uuid.uuid4().hex[:8]}"
                node_type = "tool"
                task_summary = ""
                if tool_args:
                    # 提取主要参数作为摘要
                    for key in ["query", "task", "message", "command", "file_path", "path", "url"]:
                        if key in tool_args:
                            task_summary = f"{key}: {str(tool_args[key])[:150]}"
                            break
                    if not task_summary and tool_args:
                        task_summary = json.dumps(tool_args, ensure_ascii=False)[:200]
                display_name = tool_name

            self._nodes[node_id] = {
                "id": node_id,
                "type": node_type,
                "name": display_name,
                "parent_id": parent_id,
                "status": "running",
                "start_time": self._now(),
                "end_time": None,
                "task": task_summary,
                "model": model_name if tool_name == "sub_agent" else None,
                "thinking": "",
                "reply": "",
                "tools_used": [],
                "token_speed": None,
                "context_usage": None,
                "error": None,
                "depth": self._nodes.get(parent_id, {}).get("depth", 0) + 1,
                "args": tool_args or {},
            }
            self._edges.append({"from": parent_id, "to": node_id})
            logger.info(
                f"[visualization] 节点已添加: {node_id} (type={node_type}, "
                f"parent={parent_id}, name={display_name})"
            )
            self._broadcast({
                "type": "node_added",
                "node": self._nodes[node_id],
                "edge": {"from": parent_id, "to": node_id},
            })
            return node_id

    def update_node(self, node_id: str, updates: Dict[str, Any]) -> None:
        """更新节点属性"""
        with self._lock:
            if node_id not in self._nodes:
                logger.warning(f"[visualization] 更新不存在的节点: {node_id}")
                return
            node = self._nodes[node_id]
            for key, value in updates.items():
                if key == "thinking":
                    node["thinking"] += value  # 累积思考内容
                elif key == "reply":
                    node["reply"] += value  # 累积回复内容
                elif key == "tools_used":
                    if value not in node["tools_used"]:
                        node["tools_used"].append(value)
                else:
                    node[key] = value
            self._broadcast({
                "type": "node_updated",
                "node_id": node_id,
                "updates": updates,
                "node": dict(node),  # 发送完整节点状态
            })

    def complete_node(
        self,
        node_id: str,
        status: str = "done",
        error: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None,
    ) -> None:
        """完成节点（设置结束时间和状态）"""
        with self._lock:
            if node_id not in self._nodes:
                logger.warning(f"[visualization] 完成不存在的节点: {node_id}")
                return
            node = self._nodes[node_id]
            node["status"] = status
            node["end_time"] = self._now()
            if error:
                node["error"] = error[:500]
            if result:
                # 提取结果摘要
                if isinstance(result, dict):
                    if "elapsed" in result:
                        node["elapsed"] = result["elapsed"]
                    if "steps" in result:
                        node["steps"] = result["steps"]
                    if "model" in result:
                        node["model"] = result["model"]
                    if "reply" in result and not node["reply"]:
                        node["reply"] = str(result["reply"])[:2000]
            logger.info(
                f"[visualization] 节点已完成: {node_id} (status={status}, "
                f"elapsed={node.get('end_time', 0) - node.get('start_time', 0):.1f}s)"
            )
            self._broadcast({
                "type": "node_completed",
                "node_id": node_id,
                "node": dict(node),
            })

    def emit_event(self, event: Dict[str, Any]) -> None:
        """接收并处理事件（主入口）

        事件类型：
          - 主 Agent 事件: thinking_chunk/reply_chunk/tool_start/tool_result/done
          - 子 Agent 事件: lifecycle/thinking/reply_chunk/tool_start/tool_result
          - 子事件: sub_event
        """
        try:
            event_type = event.get("type", "")

            # 确保主 Agent 节点存在
            main_id = self.ensure_main_agent()

            # 子 Agent 生命周期事件
            if event_type == "lifecycle":
                action = event.get("action", "")
                agent_id = event.get("agent_id", "")
                if action == "start":
                    # 子 Agent 开始：创建节点
                    self.add_tool_node(
                        parent_id=main_id,  # 简化：所有子 Agent 都挂在主 Agent 下
                        tool_name="sub_agent",
                        tool_args={
                            "task": event.get("task", ""),
                            "model": event.get("model", "qwen3.6"),
                        },
                        agent_id=agent_id,
                    )
                elif action == "end":
                    node_id = f"sub-agent-{agent_id[:8]}"
                    self.complete_node(
                        node_id,
                        status="done",
                        result={
                            "elapsed": event.get("elapsed"),
                            "steps": event.get("steps"),
                            "tools_used": event.get("tools_used"),
                        },
                    )
                elif action == "error":
                    node_id = f"sub-agent-{agent_id[:8]}"
                    self.complete_node(
                        node_id,
                        status="error",
                        error=event.get("error", "未知错误"),
                    )
                return

            # 主 Agent 思考片段
            if event_type == "thinking_chunk":
                self.update_node(main_id, {"thinking": event.get("content", "")})
                return

            # 主 Agent 回复片段
            if event_type == "reply_chunk":
                self.update_node(main_id, {"reply": event.get("content", "")})
                return

            # 主 Agent 完整思考
            if event_type == "thinking":
                # 完整思考已通过 thinking_chunk 累积，这里只更新状态
                return

            # 主 Agent 工具调用开始
            if event_type == "tool_start":
                tool_name = event.get("name", "")
                tool_args = event.get("args", {})
                # sub_agent 工具：创建 sub_agent 类型节点
                if tool_name == "sub_agent":
                    node_id = self.add_tool_node(
                        parent_id=main_id,
                        tool_name="sub_agent",
                        tool_args=tool_args,
                    )
                else:
                    node_id = self.add_tool_node(
                        parent_id=main_id,
                        tool_name=tool_name,
                        tool_args=tool_args,
                    )
                self._current_main_tool = tool_name
                # 使用列表存储，支持同名工具的多次调用
                if tool_name not in self._tool_node_map:
                    self._tool_node_map[tool_name] = []
                if isinstance(self._tool_node_map[tool_name], list):
                    self._tool_node_map[tool_name].append(node_id)
                else:
                    # 兼容旧格式
                    self._tool_node_map[tool_name] = [self._tool_node_map[tool_name], node_id]
                return

            # 主 Agent 工具调用结果
            if event_type == "tool_result":
                tool_name = event.get("name", "")
                result = event.get("result", {})
                # 从列表中取出最新的 running 节点
                node_list = self._tool_node_map.get(tool_name, [])
                if not isinstance(node_list, list):
                    node_list = [node_list]
                node_id = None
                for nid in reversed(node_list):
                    if nid in self._nodes and self._nodes[nid].get("status") == "running":
                        node_id = nid
                        break
                if node_id:
                    error = None
                    if isinstance(result, dict) and "error" in result:
                        error = str(result["error"])
                        self.complete_node(node_id, status="error", error=error, result=result)
                    else:
                        self.complete_node(node_id, status="done", result=result)
                    self._current_main_tool = None
                return

            # 主 Agent 完成
            if event_type == "done":
                self.update_node(main_id, {"status": "done", "end_time": self._now()})
                return

            # 子事件（子 Agent 内部的工具调用等）
            if event_type == "sub_event":
                sub_event = event.get("event", {})
                parent_tool = event.get("parent_tool", "")
                # 子 Agent 的事件由 lifecycle 和其他事件处理
                # 这里处理子 Agent 内部的 thinking/reply/tool_start/tool_result
                self._handle_sub_event(sub_event, parent_tool, main_id)
                return

            # 子 Agent 直接事件（通过 event_callback 透传）
            if event_type in ("reply_chunk", "thinking_chunk") and event.get("agent_id"):
                agent_id = event.get("agent_id", "")
                node_id = f"sub-agent-{agent_id[:8]}"
                if event_type == "thinking_chunk":
                    self.update_node(node_id, {"thinking": event.get("content", "")})
                else:
                    self.update_node(node_id, {"reply": event.get("content", "")})
                return

            if event_type in ("tool_start", "tool_result") and event.get("agent_id"):
                agent_id = event.get("agent_id", "")
                parent_node_id = f"sub-agent-{agent_id[:8]}"
                if event_type == "tool_start":
                    self.add_tool_node(
                        parent_id=parent_node_id,
                        tool_name=event.get("name", ""),
                        tool_args=event.get("args", {}),
                    )
                else:
                    tool_name = event.get("name", "")
                    result = event.get("result", {})
                    # 找到最近的同名工具节点
                    for nid in reversed(list(self._nodes.keys())):
                        node = self._nodes[nid]
                        if (node.get("type") == "tool" and
                            node.get("name") == tool_name and
                            node.get("status") == "running" and
                            node.get("parent_id") == parent_node_id):
                            if isinstance(result, dict) and "error" in result:
                                self.complete_node(nid, status="error", error=str(result["error"]), result=result)
                            else:
                                self.complete_node(nid, status="done", result=result)
                            break
                return

        except Exception as e:
            logger.error(f"[visualization] 事件处理失败: {type(e).__name__}: {e}", exc_info=True)

    def _get_latest_tool_node(self, tool_name: str) -> Optional[str]:
        """获取指定工具名的最新 running 节点 ID"""
        node_list = self._tool_node_map.get(tool_name, [])
        if not isinstance(node_list, list):
            node_list = [node_list] if node_list else []
        # 优先返回 running 状态的节点
        for nid in reversed(node_list):
            if nid in self._nodes and self._nodes[nid].get("status") == "running":
                return nid
        # 如果没有 running 的，返回最新的
        if node_list:
            return node_list[-1]
        return None

    def _handle_sub_event(self, sub_event: Dict[str, Any], parent_tool: str, main_id: str) -> None:
        """处理子事件（来自 sub_agent/deep_search/claude_code/execute_action 等工具的内部事件）"""
        sub_type = sub_event.get("type", "")

        # === 子 Agent 生命周期事件 ===
        if sub_type == "lifecycle":
            action = sub_event.get("action", "")
            agent_id = sub_event.get("agent_id", "")
            if action == "start":
                # 子 Agent 开始：找到父工具节点（sub_agent），更新其属性
                node_id = self._get_latest_tool_node(parent_tool)
                if node_id and node_id in self._nodes:
                    # 更新现有节点的属性
                    updates = {
                        "model": sub_event.get("model", "qwen3.6"),
                        "task": sub_event.get("task", "")[:200],
                        "status": "running",
                    }
                    self.update_node(node_id, updates)
            elif action == "end":
                # 子 Agent 完成
                node_id = self._get_latest_tool_node(parent_tool)
                if node_id:
                    self.complete_node(
                        node_id,
                        status="done",
                        result={
                            "elapsed": sub_event.get("elapsed"),
                            "steps": sub_event.get("steps"),
                            "tools_used": sub_event.get("tools_used"),
                        },
                    )
            elif action == "error":
                node_id = self._get_latest_tool_node(parent_tool)
                if node_id:
                    self.complete_node(
                        node_id,
                        status="error",
                        error=sub_event.get("error", "未知错误"),
                    )
            return

        # === 流式思考片段 ===
        if sub_type == "thinking_chunk":
            node_id = self._get_latest_tool_node(parent_tool)
            if node_id:
                self.update_node(node_id, {"thinking": sub_event.get("content", "")})
            return

        # === 流式回复片段 ===
        if sub_type == "reply_chunk":
            node_id = self._get_latest_tool_node(parent_tool)
            if node_id:
                self.update_node(node_id, {"reply": sub_event.get("content", "")})
            return

        # === 完整思考（兼容旧格式） ===
        if sub_type == "thinking":
            node_id = self._get_latest_tool_node(parent_tool)
            if node_id:
                self.update_node(node_id, {"thinking": sub_event.get("content", "")})
            return

        # === 完整回复（兼容旧格式） ===
        if sub_type == "reply":
            node_id = self._get_latest_tool_node(parent_tool)
            if node_id:
                self.update_node(node_id, {"reply": sub_event.get("content", "")})
            return

        # === 子工具内部的工具调用（嵌套） ===
        if sub_type == "tool_start":
            node_id = self._get_latest_tool_node(parent_tool)
            if node_id:
                child_node_id = self.add_tool_node(
                    parent_id=node_id,
                    tool_name=sub_event.get("name", ""),
                    tool_args=sub_event.get("args", {}),
                )
            return

        # === 子工具内部工具调用完成 ===
        if sub_type == "tool_result":
            tool_name = sub_event.get("name", "")
            result = sub_event.get("result", {})
            parent_node_id = self._get_latest_tool_node(parent_tool)
            if parent_node_id:
                # 找到最近的同名、running 状态的子工具节点
                for nid in reversed(list(self._nodes.keys())):
                    node = self._nodes[nid]
                    if (node.get("type") == "tool" and
                        node.get("name") == tool_name and
                        node.get("status") == "running" and
                        node.get("parent_id") == parent_node_id):
                        if isinstance(result, dict) and "error" in result:
                            self.complete_node(nid, status="error", error=str(result["error"]), result=result)
                        else:
                            self.complete_node(nid, status="done", result=result)
                        break
            return

    def _broadcast(self, event: Dict[str, Any]) -> None:
        """广播事件到所有 SSE 订阅者"""
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                logger.warning(f"[visualization] 订阅者队列已满，丢弃事件")
            except Exception as e:
                logger.warning(f"[visualization] 广播事件失败: {e}")

    async def subscribe(self) -> asyncio.Queue:
        """订阅事件流，返回一个 asyncio.Queue"""
        queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subscribers.append(queue)
        logger.info(f"[visualization] 新订阅者，当前订阅者数: {len(self._subscribers)}")
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        """取消订阅"""
        if queue in self._subscribers:
            self._subscribers.remove(queue)
            logger.info(f"[visualization] 取消订阅，当前订阅者数: {len(self._subscribers)}")

    def get_graph(self) -> Dict[str, Any]:
        """获取当前图谱状态"""
        with self._lock:
            return {
                "nodes": [dict(n) for n in self._nodes.values()],
                "edges": list(self._edges),
                "main_agent_id": self._main_agent_id,
            }

    def get_node_detail(self, node_id: str) -> Optional[Dict[str, Any]]:
        """获取节点详细信息"""
        with self._lock:
            node = self._nodes.get(node_id)
            if node:
                return dict(node)
            return None

    def clear(self) -> None:
        """清空图谱（保留主 Agent 节点）"""
        with self._lock:
            main_node = None
            if self._main_agent_id and self._main_agent_id in self._nodes:
                main_node = dict(self._nodes[self._main_agent_id])
                main_node["status"] = "running"
                main_node["start_time"] = self._now()
                main_node["end_time"] = None
                main_node["thinking"] = ""
                main_node["reply"] = ""
                main_node["tools_used"] = []
                main_node["error"] = None

            self._nodes.clear()
            self._edges.clear()
            self._tool_node_map.clear()
            self._current_main_tool = None

            if main_node:
                self._nodes[main_node["id"]] = main_node
                self._main_agent_id = main_node["id"]

            logger.info("[visualization] 图谱已清空（保留主 Agent 节点）")
            self._broadcast({
                "type": "graph_cleared",
                "main_node": main_node,
            })


# 全局单例
visualization_bus = VisualizationBus()
