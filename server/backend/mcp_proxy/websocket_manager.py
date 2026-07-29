"""MCP WebSocket 连接管理器

管理客户端 WebSocket 连接（device_id → WebSocket），
通过 WebSocket 调用客户端工具。

调用流程：
    1. 服务器生成 call_id（uuid）
    2. 用 HMAC 签名 call_id + tool_name + args + timestamp
    3. 发送 {"type": "mcp_call", "call_id": "...", "tool": "...", "args": {...},
             "timestamp": ..., "hmac": "..."}
    4. 创建 asyncio.Future 并存入 _pending_calls[call_id]
    5. 客户端执行完成后返回 {"type": "mcp_result", "call_id": "...", "result": {...}}
    6. router 收到消息后，从 _pending_calls 取出 Future 并 set_result
    7. call_tool 等待 Future 完成（带超时）

HMAC 签名算法：
    hmac_sha256(MCP_WS_SECRET, f"{call_id}|{tool_name}|{args_json}|{timestamp}")
"""
import asyncio
import json
import hmac
import hashlib
import time
import uuid
from typing import Optional, Dict, Any, Set
from pathlib import Path
import sys

# 确保能 import 主后端 config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config as cfg
from safety import get_logger

logger = get_logger("mcp_proxy.websocket_manager")


class ConnectionManager:
    """WebSocket 连接管理器（单例）

    管理 device_id → WebSocket 的映射，提供工具调用接口。
    """

    def __init__(self):
        # device_id → WebSocket 连接
        self._connections: Dict[str, Any] = {}
        # call_id → asyncio.Future，用于异步等待客户端返回
        self._pending_calls: Dict[str, asyncio.Future] = {}
        # 连接锁
        self._lock = asyncio.Lock()
        # HMAC 密钥
        self._secret = cfg.MCP_WS_SECRET.encode("utf-8")
        # 工具调用超时
        self._call_timeout = cfg.MCP_CALL_TIMEOUT
        logger.info(
            f"[init] ConnectionManager 初始化: call_timeout={self._call_timeout}s, "
            f"secret_len={len(self._secret)}"
        )

    # ============================================
    # HMAC 签名
    # ============================================
    def _sign(self, call_id: str, tool_name: str, args_json: str, timestamp: int) -> str:
        """生成 HMAC-SHA256 签名"""
        message = f"{call_id}|{tool_name}|{args_json}|{timestamp}".encode("utf-8")
        return hmac.new(self._secret, message, hashlib.sha256).hexdigest()

    def verify_signature(self, call_id: str, tool_name: str, args_json: str,
                        timestamp: int, signature: str) -> bool:
        """验证 HMAC 签名（用于客户端验证服务器请求）

        时间戳容差：±60 秒，防止重放攻击
        """
        now = int(time.time())
        if abs(now - timestamp) > 60:
            logger.warning(f"[verify] 时间戳超出容差: ts={timestamp}, now={now}")
            return False
        expected = self._sign(call_id, tool_name, args_json, timestamp)
        if not hmac.compare_digest(expected, signature):
            logger.warning(f"[verify] 签名不匹配: call_id={call_id}")
            return False
        return True

    # ============================================
    # 连接管理
    # ============================================
    async def register(self, device_id: str, websocket) -> None:
        """注册客户端连接

        如果同一 device_id 已有连接，先关闭旧连接再注册新连接。
        """
        async with self._lock:
            old_ws = self._connections.get(device_id)
            if old_ws is not None:
                logger.info(f"[register] device_id={device_id} 已有旧连接，关闭旧连接")
                try:
                    await old_ws.close(code=1000, reason="被新连接替代")
                except Exception as e:
                    logger.warning(f"[register] 关闭旧连接失败: {e}")
            self._connections[device_id] = websocket
        logger.info(f"[register] 客户端连接已注册: device_id={device_id}, "
                    f"当前连接数={len(self._connections)}")

    async def unregister(self, device_id: str) -> None:
        """注销客户端连接"""
        async with self._lock:
            if device_id in self._connections:
                del self._connections[device_id]
                logger.info(f"[unregister] 客户端连接已注销: device_id={device_id}, "
                            f"当前连接数={len(self._connections)}")
            # 取消该设备所有未完成的调用 Future
            cancelled = 0
            for call_id, future in list(self._pending_calls.items()):
                if not future.done():
                    future.set_exception(asyncio.TimeoutError(
                        f"客户端 {device_id} 断开连接，调用 {call_id} 被取消"
                    ))
                    cancelled += 1
            if cancelled:
                logger.warning(f"[unregister] 取消 {cancelled} 个未完成的调用")
                # 清理已完成的 pending calls
                self._pending_calls = {
                    cid: f for cid, f in self._pending_calls.items() if not f.done()
                }

    def get_connected_devices(self) -> Set[str]:
        """获取已连接的设备 ID 集合"""
        return set(self._connections.keys())

    def is_connected(self, device_id: str) -> bool:
        """检查设备是否已连接"""
        return device_id in self._connections

    # ============================================
    # 工具调用
    # ============================================
    async def call_tool(self, device_id: str, tool_name: str, args: dict,
                       timeout: Optional[int] = None) -> Dict[str, Any]:
        """通过 WebSocket 调用客户端工具

        Args:
            device_id: 目标设备 ID
            tool_name: 工具名称（如 screenshot、execute_command）
            args: 工具参数
            timeout: 超时秒数（默认使用 config.MCP_CALL_TIMEOUT）

        Returns:
            Dict[str, Any]: 工具执行结果
                - ok: 是否成功
                - result: 工具返回值
                - error: 错误信息
                - elapsed_ms: 耗时
        """
        actual_timeout = timeout or self._call_timeout
        # 检查设备是否连接
        websocket = self._connections.get(device_id)
        if websocket is None:
            logger.warning(f"[call_tool] 设备未连接: device_id={device_id}")
            return {
                "ok": False,
                "error": f"设备 {device_id} 未连接",
                "elapsed_ms": 0,
            }

        # 生成调用 ID
        call_id = str(uuid.uuid4())
        timestamp = int(time.time())
        args_json = json.dumps(args, ensure_ascii=False, sort_keys=True)
        signature = self._sign(call_id, tool_name, args_json, timestamp)

        # 构造调用消息（把超时时间传递给客户端，方便客户端按实际预期等待）
        message = {
            "type": "mcp_call",
            "call_id": call_id,
            "tool": tool_name,
            "args": args,
            "timestamp": timestamp,
            "hmac": signature,
            "timeout": actual_timeout,
        }

        # 创建 Future 用于异步等待
        loop = asyncio.get_event_loop()
        future = loop.create_future()
        self._pending_calls[call_id] = future

        t = time.time()
        logger.info(f"[call_tool] 发起调用: device={device_id}, tool={tool_name}, "
                    f"call_id={call_id[:8]}, timeout={actual_timeout}s")

        try:
            # 发送调用消息到客户端
            await websocket.send_json(message)
            logger.info(f"[call_tool] 已发送调用消息: call_id={call_id[:8]}")

            # 等待客户端返回结果
            result = await asyncio.wait_for(future, timeout=actual_timeout)
            elapsed = int((time.time() - t) * 1000)
            logger.info(f"[call_tool] 调用完成: call_id={call_id[:8]}, "
                        f"耗时={elapsed}ms, ok={result.get('ok', True)}")
            result["elapsed_ms"] = elapsed
            return result

        except asyncio.TimeoutError:
            elapsed = int((time.time() - t) * 1000)
            logger.error(f"[call_tool] 调用超时: call_id={call_id[:8]}, "
                         f"tool={tool_name}, timeout={actual_timeout}s")
            return {
                "ok": False,
                "error": f"工具调用超时（{actual_timeout}秒）",
                "elapsed_ms": elapsed,
                "timeout": True,
            }
        except Exception as e:
            elapsed = int((time.time() - t) * 1000)
            logger.error(f"[call_tool] 调用异常: call_id={call_id[:8]}, "
                         f"{type(e).__name__}: {e}")
            return {
                "ok": False,
                "error": f"{type(e).__name__}: {e}",
                "elapsed_ms": elapsed,
            }
        finally:
            # 清理 pending call
            self._pending_calls.pop(call_id, None)

    async def resolve_call(self, call_id: str, result: Dict[str, Any]) -> bool:
        """解析一次工具调用（由 router 在收到 mcp_result 时调用）

        Args:
            call_id: 调用 ID
            result: 客户端返回的结果

        Returns:
            bool: 是否成功解析（False 表示没有对应的 pending call）
        """
        future = self._pending_calls.get(call_id)
        if future is None:
            logger.warning(f"[resolve_call] 未找到 pending call: call_id={call_id[:8]}")
            return False
        if future.done():
            logger.warning(f"[resolve_call] pending call 已完成: call_id={call_id[:8]}")
            return False
        future.set_result(result)
        logger.info(f"[resolve_call] 已解析调用: call_id={call_id[:8]}")
        return True

    # ============================================
    # 广播
    # ============================================
    async def broadcast(self, message: Dict[str, Any]) -> int:
        """广播消息到所有连接的客户端

        Args:
            message: 要广播的消息

        Returns:
            int: 成功发送到的客户端数量
        """
        if not self._connections:
            logger.info("[broadcast] 无连接客户端，跳过广播")
            return 0

        success = 0
        failed = []
        for device_id, websocket in list(self._connections.items()):
            try:
                await websocket.send_json(message)
                success += 1
            except Exception as e:
                logger.warning(f"[broadcast] 发送到 {device_id} 失败: {e}")
                failed.append(device_id)

        # 清理失败的连接
        for device_id in failed:
            async with self._lock:
                self._connections.pop(device_id, None)

        logger.info(f"[broadcast] 广播完成: 成功={success}, 失败={len(failed)}")
        return success


# ============================================
# 单例
# ============================================
_manager_instance: Optional[ConnectionManager] = None


def get_connection_manager() -> ConnectionManager:
    """获取 ConnectionManager 单例"""
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = ConnectionManager()
    return _manager_instance
