"""OpenClaw Bridge Client（服务器端版本）

桌面宠物服务器端与 OpenClaw Gateway 的桥接客户端。

OpenClaw 是基于 WebSocket 的 Gateway，HTTP /v1/chat/completions 不工作。
正确调用方式是通过 CLI：`node openclaw.mjs agent --agent main --message "..." --json`

功能：
1. 向 OpenClaw agent 发送消息并获取回复（通过 CLI subprocess）
2. 向 OpenClaw agent 注入任务结果消息（让 agent 通知用户）
3. 健康检查（HTTP /health）

与客户端版本（legacy/backend/openclaw_bridge.py）的差异：
- 配置项从 config.py 读取（OPENCLAW_CLI_PATH/OPENCLAW_SCRIPT/OPENCLAW_AGENT_ID/OPENCLAW_TIMEOUT）
- 使用 safety.get_logger 统一日志
- 不依赖客户端的 metrics 模块（token 速度统计在服务器端可选）
"""
import asyncio
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field

# 确保能 import 主后端 config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config as cfg
from safety import get_logger

logger = get_logger("openclaw.bridge")


@dataclass
class ChatResult:
    """OpenClaw 聊天结果"""
    ok: bool
    content: str = ""
    error: str = ""
    raw: Dict[str, Any] = field(default_factory=dict)
    elapsed_ms: int = 0
    session_id: str = ""


class OpenClawBridge:
    """OpenClaw Gateway 桥接客户端（基于 CLI 调用）

    所有 CLI 调用通过 asyncio.create_subprocess_exec 异步执行，不阻塞事件循环。
    """

    def __init__(self):
        # 从 config.py 读取配置
        self.cli_path = cfg.OPENCLAW_CLI_PATH  # 通常为 "node"
        self.script = cfg.OPENCLAW_SCRIPT      # openclaw.mjs 路径
        self.timeout = cfg.OPENCLAW_TIMEOUT    # CLI 调用超时秒数
        self.agent_id = cfg.OPENCLAW_AGENT_ID  # OpenClaw agent id
        # OpenClaw 运行时目录与认证（与 openclaw-gateway.service 保持一致）
        self.home = cfg.OPENCLAW_HOME              # OPENCLAW_HOME（/root/openclaw）
        self.state_dir = cfg.OPENCLAW_STATE_DIR    # 状态目录
        self.config_path = cfg.OPENCLAW_CONFIG_PATH  # openclaw.json 配置路径
        self.base_url = "http://XXX.XX.XX.XX:18789"  # Gateway HTTP 地址（仅用于 /health）
        self.token = cfg.OPENCLAW_GATEWAY_TOKEN    # Gateway 认证 token
        logger.info(
            f"[init] OpenClawBridge 初始化: cli={self.cli_path}, script={self.script}, "
            f"agent={self.agent_id}, timeout={self.timeout}s, home={self.home}, "
            f"state_dir={self.state_dir}, has_token={bool(self.token)}"
        )

    # ---------- HTTP 健康检查 ----------
    def _http_get_sync(self, path: str, timeout: int = 5) -> Dict[str, Any]:
        """同步 GET 请求到 OpenClaw Gateway HTTP 端点（仅用于 /health）"""
        url = f"{self.base_url.rstrip('/')}{path}"
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(url, method="GET", headers=headers)
        t = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                content = resp.read().decode("utf-8", errors="replace")
                try:
                    parsed = json.loads(content)
                except json.JSONDecodeError:
                    parsed = {"_raw": content[:500]}
                return {"ok": True, "status": resp.status, "data": parsed,
                        "elapsed_ms": int((time.time() - t) * 1000)}
        except urllib.error.HTTPError as e:
            return {"ok": False, "status": e.code, "error": f"HTTP {e.code}: {e.reason}",
                    "elapsed_ms": int((time.time() - t) * 1000)}
        except Exception as e:
            return {"ok": False, "status": 0, "error": f"{type(e).__name__}: {e}",
                    "elapsed_ms": int((time.time() - t) * 1000)}

    async def health(self) -> Dict[str, Any]:
        """异步健康检查（HTTP /health）"""
        return await asyncio.to_thread(self._http_get_sync, "/health", 5)

    async def is_available(self) -> bool:
        """检查 OpenClaw 是否可用（health ok 且 script 存在）"""
        # script 可能是 "openclaw.mjs" 这种相对路径或绝对路径
        # 如果 cli_path 是 "node"，则检查 script 文件是否存在
        script_path = Path(self.script)
        if not script_path.is_absolute():
            # 相对路径无法直接判定，假定可用
            script_ok = True
        else:
            script_ok = script_path.is_file()
        if not script_ok:
            return False
        r = await self.health()
        return bool(r.get("ok") and r.get("status") == 200)

    # ---------- 异步 CLI 调用 ----------
    def _build_env(self) -> Dict[str, str]:
        """构建 subprocess 环境变量（使用 config 中配置的路径，与 Gateway systemd 服务一致）"""
        env = os.environ.copy()
        env["OPENCLAW_STATE_DIR"] = self.state_dir
        env["OPENCLAW_HOME"] = self.home
        env["OPENCLAW_CONFIG_PATH"] = self.config_path
        if self.token:
            env["OPENCLAW_GATEWAY_TOKEN"] = self.token
        return env

    async def _run_cli(self, args: List[str], timeout: Optional[int] = None) -> Dict[str, Any]:
        """
        异步执行 openclaw CLI 命令

        Args:
            args: 命令参数列表，如 ["agent", "--agent", "main", "--message", "...", "--json"]
            timeout: 超时秒数

        Returns:
            Dict: {ok, stdout, stderr, returncode, elapsed_ms, parsed(json)}
        """
        cmd = [self.cli_path, self.script] + args
        env = self._build_env()
        cwd = str(Path(self.script).resolve().parent)
        t = time.time()
        actual_timeout = timeout or self.timeout
        logger.info(f"[run_cli] 执行: {' '.join(cmd[:1])} ... {self.script} {' '.join(args[:6])}")
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                env=env,
                cwd=cwd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    proc.communicate(), timeout=actual_timeout
                )
            except asyncio.TimeoutExpired:
                # 杀死超时的子进程
                try:
                    proc.kill()
                    await proc.wait()
                except Exception:
                    pass
                elapsed = int((time.time() - t) * 1000)
                logger.error(f"[run_cli] 超时（{actual_timeout}s）")
                return {"ok": False, "error": f"CLI timeout after {actual_timeout}s",
                        "elapsed_ms": elapsed}

            stdout = stdout_bytes.decode("utf-8", errors="replace") if stdout_bytes else ""
            stderr = stderr_bytes.decode("utf-8", errors="replace") if stderr_bytes else ""
            elapsed = int((time.time() - t) * 1000)
            result: Dict[str, Any] = {
                "ok": proc.returncode == 0,
                "stdout": stdout,
                "stderr": stderr,
                "returncode": proc.returncode,
                "elapsed_ms": elapsed,
            }
            # 尝试解析 stdout 为 JSON
            if stdout.strip():
                try:
                    result["parsed"] = json.loads(stdout)
                except json.JSONDecodeError:
                    # 可能 stdout 混入了日志，尝试提取最后一行 JSON
                    lines = [ln for ln in stdout.splitlines() if ln.strip().startswith("{")]
                    if lines:
                        try:
                            result["parsed"] = json.loads(lines[-1])
                        except json.JSONDecodeError:
                            pass
            if not result["ok"]:
                logger.warning(f"[run_cli] 失败 rc={proc.returncode}: {stderr[:200]}")
            else:
                logger.info(f"[run_cli] 成功，耗时 {elapsed}ms")
            return result
        except FileNotFoundError as e:
            elapsed = int((time.time() - t) * 1000)
            logger.error(f"[run_cli] node 或 CLI 未找到: {e}")
            return {"ok": False, "error": f"node or CLI not found: {e}",
                    "elapsed_ms": elapsed}
        except Exception as e:
            elapsed = int((time.time() - t) * 1000)
            logger.error(f"[run_cli] 异常: {type(e).__name__}: {e}")
            return {"ok": False, "error": f"{type(e).__name__}: {e}",
                    "elapsed_ms": elapsed}

    # ---------- 聊天 ----------
    async def chat(
        self,
        message: str,
        session_id: Optional[str] = None,
        system_prompt: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> ChatResult:
        """
        向 OpenClaw agent 发送消息并获取回复

        Args:
            message: 用户消息内容
            session_id: 会话 ID（可选，用于多轮对话）
            system_prompt: 系统提示词（OpenClaw agent 自带 system prompt，此参数忽略）
            attachments: 附件列表（当前 CLI 不支持，忽略）

        Returns:
            ChatResult
        """
        logger.info(f"[chat] 调用 agent={self.agent_id}, 消息长度={len(message)}")
        args = [
            "agent",
            "--agent", self.agent_id,
            "--message", message,
            "--json",
            "--timeout", str(self.timeout),
        ]
        if session_id:
            args.extend(["--session-id", session_id])

        # 给 CLI 调用额外 30 秒缓冲时间
        r = await self._run_cli(args, timeout=self.timeout + 30)

        if not r.get("ok"):
            err = r.get("error") or r.get("stderr", "")[:500] or "Unknown CLI error"
            logger.error(f"[chat] 失败: {err[:200]}")
            return ChatResult(ok=False, error=err, elapsed_ms=r.get("elapsed_ms", 0))

        parsed = r.get("parsed")
        if not parsed:
            # 解析失败，但 CLI 成功，从 stdout 提取文本
            logger.warning("[chat] JSON 解析失败，使用原始 stdout")
            return ChatResult(
                ok=True,
                content=r.get("stdout", "").strip()[-2000:],
                elapsed_ms=r.get("elapsed_ms", 0),
            )

        # 从 JSON 中提取回复文本
        # OpenClaw agent --json 返回结构：
        #   { runId, status, summary, result: { payloads: [{text, mediaUrl}],
        #     meta: { finalAssistantVisibleText, finalAssistantRawText, ... } } }
        result_obj = parsed.get("result") or {}
        meta = result_obj.get("meta") or {}

        # 字段优先级：meta.finalAssistantVisibleText > meta.finalAssistantRawText > payloads[0].text
        content = (
            meta.get("finalAssistantVisibleText")
            or meta.get("finalAssistantRawText")
            or ""
        )
        if not content:
            payloads = result_obj.get("payloads") or []
            if payloads and isinstance(payloads, list):
                first = payloads[0]
                if isinstance(first, dict):
                    content = first.get("text") or first.get("content") or ""

        if not content:
            content = parsed.get("summary") or ""

        # 提取 session_id（如果返回了）
        sid = ""
        agent_meta = meta.get("agentMeta") or {}
        if isinstance(agent_meta, dict):
            sid = agent_meta.get("sessionId") or agent_meta.get("session_id") or ""
        if not sid:
            session = parsed.get("session") or {}
            if isinstance(session, dict):
                sid = session.get("id") or session.get("sessionId") or ""

        logger.info(f"[chat] 成功，回复长度={len(content)}, session={sid}, 耗时={r.get('elapsed_ms', 0)}ms")
        return ChatResult(
            ok=True,
            content=content,
            raw=parsed,
            elapsed_ms=r.get("elapsed_ms", 0),
            session_id=sid,
        )

    async def inject_result(
        self,
        task_id: str,
        result: str,
        success: bool = True,
        session_id: Optional[str] = None,
        reply_to: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        向 OpenClaw agent 注入任务执行结果

        当桌面宠物完成 OpenClaw 委派的任务后，调用此方法通知 agent。
        agent 收到结果后会通过原消息渠道（微信/邮箱等）回复用户。

        Args:
            task_id: 任务 ID（来自 notify_pet 工具的 task_id）
            result: 任务执行结果描述
            success: 是否成功
            session_id: 会话 ID（可选，用于续接对话）
            reply_to: 回复目标（可选，如 "wechat:wxid_xxx"）

        Returns:
            Dict[str, Any] 响应（包含 ok/content/elapsed_ms）
        """
        logger.info(f"[inject_result] task_id={task_id}, success={success}")
        status_text = "成功" if success else "失败"
        message = (
            f"[桌面宠物任务结果通知] task_id={task_id} 状态={status_text}\n"
            f"{result}\n"
            f"请基于以上结果，通过原始消息渠道告知用户任务完成情况。"
        )
        if reply_to:
            message += f"\n回复目标：{reply_to}"

        chat_result = await self.chat(message=message, session_id=session_id)
        return {
            "ok": chat_result.ok,
            "content": chat_result.content,
            "error": chat_result.error,
            "elapsed_ms": chat_result.elapsed_ms,
            "task_id": task_id,
        }

    # ---------- 诊断 ----------
    async def test_connection(self) -> Dict[str, Any]:
        """测试连接（返回详细信息用于调试）"""
        script_path = Path(self.script)
        if script_path.is_absolute():
            script_exists = script_path.is_file()
        else:
            # 相对路径，假设在 PATH 中可用
            script_exists = True

        result: Dict[str, Any] = {
            "base_url": self.base_url,
            "agent_id": self.agent_id,
            "cli_path": self.cli_path,
            "script": self.script,
            "script_exists": script_exists,
            "has_token": bool(self.token),
        }

        # 1. HTTP 健康检查
        health = await self.health()
        result["health"] = {"ok": health.get("ok"), "status": health.get("status")}
        if not health.get("ok"):
            result["status"] = "unreachable"
            return result

        # 2. CLI script 是否存在
        if not script_exists:
            result["status"] = "script_missing"
            return result

        result["status"] = "ok"
        return result


# ============================================
# 全局单例
# ============================================
_bridge_instance: Optional[OpenClawBridge] = None


def get_bridge() -> OpenClawBridge:
    """获取 OpenClaw 桥接客户端单例"""
    global _bridge_instance
    if _bridge_instance is None:
        _bridge_instance = OpenClawBridge()
    return _bridge_instance
