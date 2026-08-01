"""LM Studio 模型管理器

管理 LM Studio (llmster) 进程：启动 daemon、加载/卸载模型、代理 API。
显存限制下一次只加载一个模型。

增强的进程生命周期管理：
- 加载模型前检查是否已加载，避免重复 load 产生多个 llama-server
- unload 后主动等待并强制清理残留的 llama-server 进程
- 启动时清理孤儿 llama-server 进程
- 定期检查并限制 llama-server 实例数量
"""
import subprocess
import threading
import time
import os
import signal
import json
import re
import glob
import logging
from pathlib import Path
from typing import Optional, List, Dict, Tuple

import config as cfg_module

# 优先使用统一日志系统；导入失败时回退到标准 logging
try:
    from safety import get_logger
    logger = get_logger("model_manager")
except Exception:
    logger = logging.getLogger("model_manager")


class ModelManager:
    """管理 LM Studio 生命周期"""

    def __init__(self):
        self._current_model: Optional[str] = None
        self._lock = threading.Lock()
        self._log_lines: list = []
        self._max_log_lines = 500
        self._daemon_started = False
        # 启动时执行一次清理
        logger.info("[PROCESS_LIFECYCLE] ModelManager 初始化，开始清理残留 llama-server")
        cleaned = self._cleanup_orphan_llama_servers(safe_mode=True)
        logger.info(f"[PROCESS_LIFECYCLE] 初始化清理完成，共清理 {cleaned} 个残留进程")

    @property
    def current_model(self) -> Optional[str]:
        return self._current_model

    @property
    def is_running(self) -> bool:
        """检查 LM Studio daemon 是否运行且模型已加载"""
        if not self._check_daemon_status():
            return False
        # 检查是否有模型已加载
        return self._check_model_loaded()

    def get_status(self) -> dict:
        """获取当前状态（含 llama-server 进程数与内存占用）"""
        daemon_running = self._check_daemon_status()
        llama_pids = self._get_llama_server_pids()
        memory_mb = self._get_total_llama_memory_mb()
        memory_threshold_mb = getattr(cfg_module, "LLAMA_SERVER_MEMORY_THRESHOLD_MB", 32768)
        loaded_models = self._get_loaded_models()
        return {
            "running": daemon_running and self._current_model is not None,
            "current_model": self._current_model,
            "current_model_info": cfg_module.get_model_config(self._current_model) if self._current_model else None,
            "loaded_models": loaded_models,
            "loaded_models_count": len(loaded_models),
            "available_models": cfg_module.list_models(),
            "daemon_running": daemon_running,
            "llama_server_count": len(llama_pids),
            "llama_server_pids": llama_pids,
            "llama_server_memory_mb": memory_mb,
            "llama_server_memory_threshold_mb": memory_threshold_mb,
            "max_llama_servers": getattr(cfg_module, "LLAMA_SERVER_MAX_COUNT", 2),
            "pid": None,  # LM Studio daemon 管理自己的进程
        }

    def get_logs(self, lines: int = 50) -> list:
        """获取最近的日志"""
        return self._log_lines[-lines:]

    def _run_lms(self, args: list, timeout: int = 60) -> tuple:
        """运行 lms 命令，返回 (returncode, stdout, stderr)"""
        cmd = [cfg_module.LMSTUDIO_BIN] + args
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout
            )
            return result.returncode, result.stdout.strip(), result.stderr.strip()
        except FileNotFoundError:
            return -1, "", f"lms 命令不存在: {cfg_module.LMSTUDIO_BIN}"
        except subprocess.TimeoutExpired:
            return -1, "", f"命令超时: {' '.join(args)}"
        except Exception as e:
            return -1, "", str(e)

    def _check_daemon_status(self) -> bool:
        """检查 LM Studio daemon 是否运行"""
        rc, out, err = self._run_lms(["daemon", "status", "--json"], timeout=10)
        if rc == 0:
            try:
                data = json.loads(out)
                return data.get("isDaemon", False) or data.get("status") == "running"
            except Exception:
                return "running" in out.lower()
        return False

    def _check_model_loaded(self) -> bool:
        """检查当前是否有模型已加载（使用 lms ps --json）"""
        loaded = self._get_loaded_models()
        # 如果我们知道当前模型，精确匹配
        if self._current_model:
            return self._current_model in loaded
        # 否则只要 LM Studio 报告有模型在运行就认为已加载
        return len(loaded) > 0

    def _get_loaded_models(self) -> List[str]:
        """获取 LM Studio 当前已加载的模型标识符列表"""
        rc, out, err = self._run_lms(["ps", "--json"], timeout=10)
        if rc != 0:
            return []
        try:
            data = json.loads(out)
            models = data if isinstance(data, list) else data.get("models", [])
            identifiers = []
            for m in models:
                identifier = m.get("identifier", "") or m.get("id", "") or m.get("modelKey", "")
                if identifier:
                    identifiers.append(identifier)
            return identifiers
        except Exception:
            return []

    def _get_loaded_model_params(self, identifier: str) -> Tuple[Optional[int], Optional[int]]:
        """获取指定已加载模型的实际上下文长度和 TTL（秒）

        用于检测 LM Studio daemon 自动加载（参数可能不正确）与后端配置不一致的情况。
        """
        rc, out, err = self._run_lms(["ps", "--json"], timeout=10)
        if rc != 0:
            return None, None
        try:
            data = json.loads(out)
            models = data if isinstance(data, list) else data.get("models", [])
            for m in models:
                mid = m.get("identifier", "") or m.get("id", "") or m.get("modelKey", "")
                # 精确匹配 identifier，或 modelKey 包含目标名
                if mid == identifier or identifier in str(mid):
                    ctx = m.get("contextLength")
                    ttl_ms = m.get("ttlMs")
                    ttl_sec = int(ttl_ms / 1000) if ttl_ms is not None else None
                    return ctx, ttl_sec
        except Exception:
            pass
        return None, None

    def _verify_model_params(self, identifier: str, expected_ctx: int, expected_ttl: int) -> Tuple[bool, str]:
        """验证已加载模型的参数是否与配置一致

        检测场景：
        - LM Studio daemon 启动时自动加载模型，使用了默认参数（ctx=8192, gpu_layers=auto）
          而非后端配置的参数（ctx=32768, gpu=max）
        - 模型被外部工具（如 lms CLI）用错误参数重新加载
        - 模型被卸载（lms ps 返回空）——必须重新加载
        - 模型进程还在但 GPU 显存已释放（llama-server 崩溃后残留）——必须重新加载

        Args:
            identifier: 模型标识符
            expected_ctx: 配置期望的上下文长度
            expected_ttl: 配置期望的 TTL（秒）

        Returns:
            (是否匹配, 不匹配原因描述)
        """
        actual_ctx, actual_ttl = self._get_loaded_model_params(identifier)
        if actual_ctx is None:
            # lms ps 返回空或未找到模型 → 模型未加载，必须重载
            reason = f"模型 {identifier} 未加载（lms ps 未找到），需要重新加载"
            logger.warning(f"[MODEL_VERIFY] {reason}")
            return False, reason

        # 上下文长度检查：允许 LM Studio 因显存不足自动降低，但必须大于阈值
        # 阈值设为配置值的 50%，低于此值认为参数严重不匹配（如默认 8192 vs 配置 32768）
        ctx_threshold = max(expected_ctx // 2, 8192)
        if actual_ctx < ctx_threshold:
            reason = (
                f"上下文长度严重不匹配: 实际={actual_ctx}, 期望={expected_ctx}, "
                f"阈值={ctx_threshold}（疑似 LM Studio 自动加载用了默认参数）"
            )
            logger.warning(f"[MODEL_VERIFY] {reason}")
            return False, reason

        # TTL 检查：配置要求常驻（ttl >= 604800），实际却很短
        if expected_ttl >= 604800 and actual_ttl is not None and actual_ttl < 3600:
            reason = f"TTL 不匹配: 实际={actual_ttl}s, 期望=常驻(>=604800s)"
            logger.warning(f"[MODEL_VERIFY] {reason}")
            return False, reason

        # GPU 显存检查：模型标记为已加载，但 GPU 显存过低说明 llama-server 已崩溃
        gpu_mem_mb = self._get_gpu_memory_used_mb()
        if gpu_mem_mb is not None and gpu_mem_mb < 2048:
            reason = (
                f"GPU 显存过低: {gpu_mem_mb}MB（阈值 2048MB），"
                f"模型 {identifier} 虽标记为已加载但实际已崩溃，需要重新加载"
            )
            logger.warning(f"[MODEL_VERIFY] {reason}")
            return False, reason

        logger.info(
            f"[MODEL_VERIFY] 参数匹配: ctx={actual_ctx}/{expected_ctx}, ttl={actual_ttl}/{expected_ttl}, "
            f"gpu_mem={gpu_mem_mb}MB"
        )
        return True, "参数匹配"

    def _get_gpu_memory_used_mb(self) -> Optional[int]:
        """获取 GPU 已用显存（MB），通过 nvidia-smi 查询

        Returns:
            显存使用量（MB），查询失败返回 None
        """
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                return int(result.stdout.strip())
        except Exception as e:
            logger.debug(f"[GPU_MEM] 查询 GPU 显存失败: {e}")
        return None

    def _get_llama_server_pids(self) -> List[int]:
        """获取系统中所有 llama-server 进程的 PID 列表"""
        pids = []
        try:
            # 使用 pgrep 查找
            result = subprocess.run(
                ["pgrep", "-f", "llama-server"],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                for line in result.stdout.strip().splitlines():
                    line = line.strip()
                    if line.isdigit():
                        pids.append(int(line))
        except Exception as e:
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 获取 llama-server PID 失败: {e}")
        return pids

    def _is_process_alive(self, pid: int) -> bool:
        """检查进程是否仍然存在"""
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except Exception:
            return True

    def _get_process_memory_mb(self, pid: int) -> int:
        """获取指定进程的 RSS 内存占用（MB），失败返回 0"""
        try:
            with open(f"/proc/{pid}/status", "r") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        # 格式: VmRSS:    123456 kB
                        parts = line.split()
                        if len(parts) >= 2:
                            return int(parts[1]) // 1024
        except Exception:
            pass
        return 0

    def _get_total_llama_memory_mb(self) -> int:
        """获取所有 llama-server 进程的总 RSS 内存占用（MB）"""
        total = 0
        for pid in self._get_llama_server_pids():
            total += self._get_process_memory_mb(pid)
        return total

    def _get_process_start_time(self, pid: int) -> float:
        """获取进程启动时间（用于排序，值越小启动越早）"""
        try:
            # /proc/{pid}/stat 第 22 个字段是 starttime（clock ticks since boot）
            with open(f"/proc/{pid}/stat", "r") as f:
                data = f.read()
            # 命令名在括号内，可能包含空格，需特殊处理
            idx = data.rfind(")")
            if idx == -1:
                return 0.0
            fields = data[idx + 2 :].split()
            if len(fields) >= 20:
                return float(fields[19])
        except Exception:
            pass
        return 0.0

    def _get_parent_pid(self, pid: int) -> Optional[int]:
        """获取指定进程的父进程 PID"""
        try:
            with open(f"/proc/{pid}/status", "r") as f:
                for line in f:
                    if line.startswith("PPid:"):
                        return int(line.split()[1])
        except Exception:
            pass
        return None

    def _get_process_comm(self, pid: int) -> str:
        """获取指定进程的 comm 名称（/proc/{pid}/comm）"""
        try:
            with open(f"/proc/{pid}/comm", "r") as f:
                return f.read().strip()
        except Exception:
            return ""

    def _kill_llama_servers(self, pids: List[int], grace_period: float = 3.0) -> None:
        """先发送 SIGTERM，超时后发送 SIGKILL 强制结束 llama-server 进程"""
        if not pids:
            return
        msg = f"清理 llama-server 进程: {pids}"
        self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] {msg}")
        logger.warning(f"[PROCESS_LIFECYCLE] {msg}")
        # 第一阶段：SIGTERM
        for pid in pids:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            except Exception as e:
                self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] SIGTERM pid={pid} 失败: {e}")

        # 等待进程退出
        deadline = time.time() + grace_period
        remaining = list(pids)
        while remaining and time.time() < deadline:
            still_alive = [pid for pid in remaining if self._is_process_alive(pid)]
            remaining = still_alive
            if remaining:
                time.sleep(0.2)

        # 第二阶段：SIGKILL
        for pid in remaining:
            try:
                os.kill(pid, signal.SIGKILL)
                logger.warning(f"[PROCESS_LIFECYCLE] SIGKILL pid={pid}")
            except ProcessLookupError:
                pass
            except Exception as e:
                err_msg = f"SIGKILL pid={pid} 失败: {e}"
                self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] {err_msg}")
                logger.error(f"[PROCESS_LIFECYCLE] {err_msg}")

        # 最终确认
        if remaining:
            time.sleep(0.3)
            still_alive = [pid for pid in remaining if self._is_process_alive(pid)]
            if still_alive:
                err_msg = f"仍有 llama-server 残留: {still_alive}"
                self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] {err_msg}")
                logger.error(f"[PROCESS_LIFECYCLE] {err_msg}")
            else:
                ok_msg = "llama-server 清理完成"
                self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] {ok_msg}")
                logger.info(f"[PROCESS_LIFECYCLE] {ok_msg}")

    def _cleanup_orphan_llama_servers(self, safe_mode: bool = False) -> int:
        """
        清理孤儿的 llama-server 进程。
        safe_mode=True 时只清理明显无父进程或父进程为 init 的进程。
        返回清理的进程数量。
        """
        pids = self._get_llama_server_pids()
        if not pids:
            return 0

        to_kill = []
        for pid in pids:
            ppid = self._get_parent_pid(pid)
            parent_comm = self._get_process_comm(ppid) if ppid else ""
            try:
                # 安全模式：只清理父进程为 init(1)、父进程已不存在、
                # 或父进程不是 LM Studio (llmster/lms) 和后端 (python3) 的孤儿进程
                if safe_mode:
                    if ppid == 1:
                        to_kill.append(pid)
                    elif ppid is None:
                        to_kill.append(pid)
                    elif not self._is_process_alive(ppid):
                        to_kill.append(pid)
                    elif parent_comm and parent_comm not in ("llmster", "lms", "python3", "python"):
                        # 父进程存在但不是合法的 LM Studio / 后端进程，视为孤儿
                        to_kill.append(pid)
                else:
                    to_kill.append(pid)
            except Exception:
                # 无法读取状态，视为可清理
                to_kill.append(pid)

        if to_kill:
            msg = f"发现 {len(pids)} 个 llama-server，准备清理 {len(to_kill)} 个"
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] {msg}")
            logger.warning(f"[PROCESS_LIFECYCLE] {msg} | pids={pids} | to_kill={to_kill}")
            self._kill_llama_servers(to_kill)
        return len(to_kill)

    def _start_daemon(self) -> bool:
        """启动 LM Studio daemon（启动前清理孤儿 llama-server）"""
        # 启动 daemon 前，清理可能残留的孤儿 llama-server，避免端口/显存冲突
        self._cleanup_orphan_llama_servers(safe_mode=True)

        if self._check_daemon_status():
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] LM Studio daemon 已在运行")
            self._daemon_started = True
            return True

        self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 正在启动 LM Studio daemon...")
        rc, out, err = self._run_lms(["daemon", "up"], timeout=60)
        if rc == 0:
            self._daemon_started = True
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] LM Studio daemon 启动成功")
            return True
        else:
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] daemon 启动失败: {err}")
            return False

    def _start_server(self) -> bool:
        """启动 LM Studio API 服务器"""
        # 检查服务器是否已运行
        if self._check_server_ready():
            return True

        self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 正在启动 LM Studio 服务器...")
        # lms server start --port --bind
        rc, out, err = self._run_lms([
            "server", "start",
            "--port", str(cfg_module.LMSTUDIO_PORT),
            "--bind", cfg_module.HOST,
        ], timeout=30)
        if rc == 0:
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] LM Studio 服务器已启动")
            return True
        else:
            # 可能已经启动了
            if self._check_server_ready():
                return True
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 服务器启动失败: {err}")
            return False

    def _check_server_ready(self) -> bool:
        """检查 LM Studio 服务器是否就绪"""
        try:
            import urllib.request
            url = f"http://localhost:{cfg_module.LMSTUDIO_PORT}/v1/models"
            req = urllib.request.Request(url)
            resp = urllib.request.urlopen(req, timeout=5)
            return resp.status == 200
        except Exception:
            return False

    def _limit_llama_server_count(self, max_allowed: int = 1) -> None:
        """限制 llama-server 实例数量，保留最新的，杀掉多余的"""
        pids = self._get_llama_server_pids()
        if len(pids) <= max_allowed:
            return
        msg = f"llama-server 数量 {len(pids)} 超过阈值 {max_allowed}，准备清理"
        self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] {msg}")
        logger.warning(f"[PROCESS_LIFECYCLE] {msg} | pids={pids}")
        # 按进程启动时间排序，保留最新的（启动时间值越大越新）
        pid_start_times = []
        for pid in pids:
            pid_start_times.append((pid, self._get_process_start_time(pid)))
        pid_start_times.sort(key=lambda x: x[1], reverse=True)
        to_kill = [pid for pid, _ in pid_start_times[max_allowed:]]
        self._kill_llama_servers(to_kill)

    def _emergency_memory_cleanup(self) -> bool:
        """
        紧急内存清理：当所有 llama-server 的总 RSS 超过阈值时，强制清理全部 llama-server。
        返回是否触发了清理。
        """
        threshold_mb = getattr(cfg_module, "LLAMA_SERVER_MEMORY_THRESHOLD_MB", 32768)
        total_mb = self._get_total_llama_memory_mb()
        if total_mb < threshold_mb:
            return False

        msg = (
            f"llama-server 总内存 {total_mb}MB 超过紧急阈值 {threshold_mb}MB，"
            f"触发强制清理"
        )
        self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] {msg}")
        logger.critical(f"[PROCESS_LIFECYCLE] {msg}")
        pids = self._get_llama_server_pids()
        if pids:
            self._kill_llama_servers(pids, grace_period=1.0)
        return True

    def _import_model(self, model_name: str) -> bool:
        """导入模型文件到 LM Studio（如果尚未导入）"""
        mcfg = cfg_module.get_model_config(model_name)
        if not mcfg:
            return False

        model_path = mcfg["model_path"]
        if not Path(model_path).exists():
            return False

        # 检查模型是否已在 LM Studio 中
        rc, out, err = self._run_lms(["ls", "--json"], timeout=15)
        if rc == 0:
            try:
                models = json.loads(out) if out else []
                for m in models:
                    # 检查模型标识符
                    if model_name in str(m.get("modelKey", "")) or model_name in str(m.get("displayName", "").lower()):
                        return True  # 已导入
            except Exception:
                pass

        # 导入模型（使用符号链接，避免移动文件）
        # user-repo 格式：publisher/model-name
        user_repo = mcfg.get("user_repo", "custom/models")
        import_args = ["import", "-y", "--symbolic-link", "--user-repo", user_repo, model_path]

        rc, out, err = self._run_lms(import_args, timeout=60)
        if rc == 0:
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 模型已导入: {model_name}")

            # 如果有 mmproj，也导入
            if mcfg.get("has_mmproj") and Path(mcfg["mmproj_path"]).exists():
                mmproj_args = ["import", "-y", "--symbolic-link", "--user-repo", user_repo, mcfg["mmproj_path"]]
                self._run_lms(mmproj_args, timeout=60)
                self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] mmproj 已导入: {model_name}")

            return True
        else:
            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 模型导入失败: {err}")
            return False

    def load_model(self, model_name: str) -> dict:
        """加载指定模型（严格管理 llama-server 生命周期）

        加载流程：
          - 若目标模型已加载，跳过重复加载
          - 否则先卸载当前模型，再加载新模型
          - 限制 llama-server 数量为 LLAMA_SERVER_MAX_COUNT（默认 1）

        注：深度搜索功能复用主模型（qwen3.6），通过独立 messages 数组实现上下文隔离，
        不再需要双模型共存机制。
        """
        with self._lock:
            mcfg = cfg_module.get_model_config(model_name)
            if not mcfg:
                return {"success": False, "error": f"未知模型: {model_name}"}

            if not Path(mcfg["model_path"]).exists():
                return {"success": False, "error": f"模型文件不存在: {mcfg['model_path']}"}

            identifier = mcfg.get("identifier", model_name)
            # 允许的最大 llama-server 实例数（默认 1，深度搜索复用主模型不需要多实例）
            max_instances = getattr(cfg_module, "LLAMA_SERVER_MAX_COUNT", 1)

            # 启动 daemon（会清理孤儿 llama-server）
            if not self._start_daemon():
                return {"success": False, "error": "LM Studio daemon 启动失败"}

            # 启动服务器
            if not self._start_server():
                return {"success": False, "error": "LM Studio 服务器启动失败"}

            # 关键：检查目标模型是否已加载，避免重复 load 导致 llama-server 堆积
            loaded_models = self._get_loaded_models()
            if identifier in loaded_models or model_name in loaded_models:
                # 验证已加载模型的参数是否与配置一致
                # 防止 LM Studio daemon 自动加载用了默认参数（ctx=8192 而非配置的 262144）
                gpu_offload_chk = mcfg.get("gpu_offload", 1.0)
                ctx_len_chk = mcfg.get("context_length", 32768)
                ttl_chk = mcfg.get("ttl", 0)
                ttl_value_chk = int(ttl_chk) if ttl_chk is not None else 604800
                if ttl_value_chk <= 0:
                    ttl_value_chk = 604800
                ttl_value_chk = min(ttl_value_chk, 604800)

                params_ok, reason = self._verify_model_params(identifier, ctx_len_chk, ttl_value_chk)
                if params_ok:
                    self._current_model = model_name
                    self._log_lines.append(
                        f"[{time.strftime('%H:%M:%S')}] 模型 {model_name} 已加载且参数匹配，跳过重复加载"
                    )
                    self._limit_llama_server_count(max_allowed=max_instances)
                    return {"success": True, "model": model_name, "skipped": True}
                else:
                    # 参数不匹配：卸载后用正确参数重新加载
                    self._log_lines.append(
                        f"[{time.strftime('%H:%M:%S')}] 模型 {model_name} 已加载但参数不匹配，"
                        f"准备卸载后重新加载: {reason}"
                    )
                    logger.warning(f"[MODEL_LOAD] 检测到参数不匹配，触发自动修复: {reason}")
                    self._unload_internal()
                    # 卸载后继续走下面的加载流程（不 return）

            # 加载不同模型前，先彻底卸载当前模型
            if self._current_model and self._current_model != model_name:
                self._unload_internal()
            # 再次限制 llama-server 数量，确保卸载干净
            self._limit_llama_server_count(max_allowed=0)

            # 导入模型
            self._import_model(model_name)

            gpu_offload = mcfg.get("gpu_offload", 1.0)
            ctx_len = mcfg.get("context_length", 32768)
            ttl = mcfg.get("ttl", 0)
            parallel = mcfg.get("parallel", 1)
            batch_size = mcfg.get("batch_size", 512)
            flash_attention = mcfg.get("flash_attention", True)

            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 正在加载模型: {model_name}")

            # lms load <model-key> --gpu=<offload> --context-length=<len> --identifier=<name>
            # 注意：gpu_offload 可以是 float（如 1.0 表示全部 offload）或 int（如 16 表示 16 层）
            if isinstance(gpu_offload, float):
                gpu_arg = "max" if gpu_offload >= 1.0 else str(gpu_offload)
            else:
                # int 类型：表示 GPU 层数
                gpu_arg = str(gpu_offload)

            load_args = [
                "load", "-y",
                "--gpu", gpu_arg,
                "--context-length", str(ctx_len),
                "--identifier", identifier,
                model_name,  # model-key
            ]
            # ttl<=0 表示保持常加载；LM Studio 要求 --ttl 至少为 1。
            # 实测超过 604800（7 天）会导致 llama-server 崩溃，因此上限 7 天。
            ttl_value = int(ttl) if ttl is not None else 604800
            if ttl_value <= 0:
                ttl_value = 604800
            ttl_value = min(ttl_value, 604800)
            load_args.extend(["--ttl", str(ttl_value)])

            # 并行 slot 数量（减少 KV cache 占用，防止显存不足导致崩溃）
            if parallel and int(parallel) >= 1:
                load_args.extend(["--parallel", str(int(parallel))])

            # 性能优化参数：batch size 与 Flash Attention
            # 部分旧版 lms 可能不支持，加载失败时会回退到不带这些参数的备用命令
            perf_args = []
            if batch_size and int(batch_size) >= 1:
                perf_args.extend(["--batch-size", str(int(batch_size))])
            if flash_attention:
                perf_args.append("--flash-attn")
            load_args.extend(perf_args)

            rc, out, err = self._run_lms(load_args, timeout=cfg_module.LMSTUDIO_STARTUP_TIMEOUT)
            if rc != 0:
                # 尝试不带 --identifier、--parallel 与性能参数（旧版本可能不支持）
                load_args_alt = [
                    "load", "-y",
                    "--gpu", gpu_arg,
                    "--context-length", str(ctx_len),
                    "--ttl", str(ttl_value),
                    model_name,
                ]
                rc, out, err = self._run_lms(load_args_alt, timeout=cfg_module.LMSTUDIO_STARTUP_TIMEOUT)

            if rc == 0:
                self._current_model = model_name
                self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 模型加载成功: {model_name}")

                # 检查 LM Studio 实际加载参数（上下文长度、TTL 等）
                try:
                    actual_ctx, actual_ttl = self._get_loaded_model_params(identifier)
                    if actual_ctx is not None:
                        if actual_ctx < ctx_len:
                            warn_msg = (
                                f"目标上下文 {ctx_len} 未完全生效，"
                                f"实际加载为 {actual_ctx}。"
                                f"可能因显存不足被 LM Studio 自动限制。"
                            )
                            self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 警告: {warn_msg}")
                            logger.warning(f"[MODEL_LOAD] {warn_msg}")
                        else:
                            logger.info(f"[MODEL_LOAD] 上下文长度已生效: {actual_ctx}")
                    if actual_ttl is not None:
                        logger.info(f"[MODEL_LOAD] TTL 已生效: {actual_ttl}s")
                except Exception as e:
                    logger.warning(f"[MODEL_LOAD] 检查实际加载参数失败: {e}")

                # 加载成功后限制数量
                self._limit_llama_server_count(max_allowed=max_instances)
                return {
                    "success": True,
                    "model": model_name,
                    "max_instances": max_instances,
                }
            else:
                self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 模型加载失败: {err}")
                # 加载失败时清理残留进程
                self._limit_llama_server_count(max_allowed=0)
                return {"success": False, "error": f"模型加载失败: {err}"}

    def _unload_internal(self) -> dict:
        """内部卸载方法（不加锁）：lms unload + 强制清理 llama-server"""
        if not self._current_model:
            # 没有记录的模型，也尝试清理残留的 llama-server
            self._limit_llama_server_count(max_allowed=0)
            return {"success": True, "message": "没有运行中的模型"}

        model_name = self._current_model
        self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 正在卸载模型: {model_name}")

        # 先记录当前 llama-server PID
        pids_before = set(self._get_llama_server_pids())

        # 调用 LM Studio 卸载
        rc, out, err = self._run_lms(["unload", "--all"], timeout=30)
        self._current_model = None

        # 等待并强制清理 llama-server 进程
        self._wait_for_llama_servers_exit(pids_before, timeout=5.0)

        # 最后再限制一次数量
        self._limit_llama_server_count(max_allowed=0)

        self._log_lines.append(f"[{time.strftime('%H:%M:%S')}] 模型已卸载: {model_name}")
        return {"success": True, "message": "模型已卸载"}

    def _wait_for_llama_servers_exit(self, expected_pids: set, timeout: float = 5.0) -> None:
        """等待指定 llama-server PID 退出，超时后强制 kill"""
        if not expected_pids:
            return
        deadline = time.time() + timeout
        remaining = set(expected_pids)
        while remaining and time.time() < deadline:
            still_alive = set()
            for pid in remaining:
                try:
                    os.kill(pid, 0)
                    still_alive.add(pid)
                except ProcessLookupError:
                    pass
                except Exception:
                    still_alive.add(pid)
            remaining = still_alive
            if remaining:
                time.sleep(0.3)
        if remaining:
            self._log_lines.append(
                f"[{time.strftime('%H:%M:%S')}] unload 后 {len(remaining)} 个 llama-server 未退出，强制清理"
            )
            self._kill_llama_servers(list(remaining))

    def unload_model(self) -> dict:
        """卸载当前模型"""
        with self._lock:
            return self._unload_internal()

    def switch_to_model(self, target_model: str, reason: str = "") -> dict:
        """切换到指定模型（双模型调度）

        利用 mmap page cache 实现"不从硬盘加载"：
        - 服务器 RAM 充足（1TB），模型文件首次加载后会缓存在 page cache 中
        - unload 模型后，llama-server 进程退出但模型文件仍保留在 page cache
        - load 新模型时从 page cache 读取（RAM 速度），不走硬盘 IO
        - GPU 一次只加载一个模型（16GB 显存限制）

        Args:
            target_model: 目标模型名（必须在 config.MODELS 中定义）
            reason: 切换原因（用于日志）

        Returns:
            {"success": bool, "model": str, "skipped": bool, "error": str}
        """
        with self._lock:
            mcfg = cfg_module.get_model_config(target_model)
            if not mcfg:
                return {"success": False, "error": f"未知模型: {target_model}"}

            identifier = mcfg.get("identifier", target_model)

            # 如果目标模型已加载且参数匹配，跳过切换
            loaded_models = self._get_loaded_models()
            if identifier in loaded_models or target_model in loaded_models:
                ttl_val = int(mcfg.get("ttl", 0) or 604800)
                ttl_val = max(1, min(ttl_val, 604800))
                params_ok, _ = self._verify_model_params(
                    identifier, mcfg.get("context_length", 32768), ttl_val
                )
                if params_ok:
                    self._current_model = target_model
                    logger.info(
                        f"[MODEL_SWITCH] 模型 {target_model} 已加载且参数匹配，跳过切换"
                        f"（reason={reason}）"
                    )
                    return {"success": True, "model": target_model, "skipped": True}
                else:
                    logger.info(
                        f"[MODEL_SWITCH] 模型 {target_model} 已加载但参数不匹配，"
                        f"将卸载后重新加载（reason={reason}）"
                    )
            else:
                logger.info(
                    f"[MODEL_SWITCH] 切换模型: {self._current_model} -> {target_model}"
                    f"（reason={reason}）"
                )

            # 如果当前有不同模型在运行，先卸载（模型文件保留在 page cache 中）
            if self._current_model and self._current_model != target_model:
                old_model = self._current_model
                logger.info(
                    f"[MODEL_SWITCH] 卸载当前模型 {old_model}（文件保留在 page cache）"
                )
                self._unload_internal()

        # 在锁外调用 load_model（它会自行加锁，避免递归死锁）
        result = self.load_model(target_model)
        if result.get("success"):
            logger.info(
                f"[MODEL_SWITCH] 成功切换到 {target_model}（reason={reason}）"
            )
        else:
            logger.error(
                f"[MODEL_SWITCH] 切换到 {target_model} 失败: {result.get('error')}"
                f"（reason={reason}）"
            )
        return result

    def restore_default_model(self, reason: str = "") -> dict:
        """恢复到默认模型（主模型）

        在 Claude Code 调用结束后调用，将 GPU 还给主模型。
        利用 page cache 加速重载（主模型文件已在 RAM 中）。
        """
        default = cfg_module.DEFAULT_MODEL
        return self.switch_to_model(default, reason=f"restore_default: {reason}")

    def periodic_cleanup(self, max_llama_servers: int = 1) -> None:
        """定期清理调用入口：限制 llama-server 数量、清理孤儿进程、检查内存阈值、验证模型参数

        新增：模型参数验证。运行期间若发现已加载模型的参数与配置不一致
        （例如被外部工具重新加载用了默认参数），自动卸载后用正确参数重新加载。
        """
        # 第一阶段：在锁内完成清理和参数检测
        model_to_reload: Optional[str] = None
        reload_reason: str = ""
        with self._lock:
            pids_before = self._get_llama_server_pids()
            memory_before_mb = self._get_total_llama_memory_mb()
            logger.info(
                f"[PROCESS_LIFECYCLE] 定期清理开始 | "
                f"llama-server 数量={len(pids_before)} | pids={pids_before} | 总内存={memory_before_mb}MB"
            )

            # 1. 紧急内存清理（总 RSS 超过阈值时全部清理）
            if self._emergency_memory_cleanup():
                logger.warning("[PROCESS_LIFECYCLE] 已触发紧急内存清理")
                return

            # 2. 限制实例数量
            self._limit_llama_server_count(max_allowed=max_llama_servers)

            # 3. 清理孤儿进程
            cleaned = self._cleanup_orphan_llama_servers(safe_mode=True)

            # 4. 模型参数验证（防止运行期间参数被外部改变）
            if self._current_model:
                mcfg = cfg_module.get_model_config(self._current_model)
                if mcfg:
                    identifier = mcfg.get("identifier", self._current_model)
                    expected_ctx = mcfg.get("context_length", 32768)
                    expected_ttl = mcfg.get("ttl", 0)
                    ttl_val = int(expected_ttl) if expected_ttl is not None else 604800
                    if ttl_val <= 0:
                        ttl_val = 604800
                    ttl_val = min(ttl_val, 604800)

                    params_ok, reason = self._verify_model_params(
                        identifier, expected_ctx, ttl_val
                    )
                    if not params_ok:
                        logger.warning(
                            f"[PROCESS_LIFECYCLE] 运行期参数不匹配，触发自动修复: {reason}"
                        )
                        self._log_lines.append(
                            f"[{time.strftime('%H:%M:%S')}] 定期清理发现参数不匹配，重新加载模型: {reason}"
                        )
                        # 记录需要重载的模型名，等释放锁后再调用 load_model（避免死锁）
                        model_to_reload = self._current_model
                        reload_reason = reason
                        # 先卸载错误参数的模型
                        self._unload_internal()

            pids_after = self._get_llama_server_pids()
            memory_after_mb = self._get_total_llama_memory_mb()
            logger.info(
                f"[PROCESS_LIFECYCLE] 定期清理完成 | "
                f"llama-server 数量={len(pids_after)} | pids={pids_after} | 总内存={memory_after_mb}MB | "
                f"清理孤儿进程数={cleaned}"
            )

        # 第二阶段：在锁外重新加载模型（load_model 会自行加锁）
        if model_to_reload:
            logger.info(f"[PROCESS_LIFECYCLE] 开始用正确参数重新加载模型: {model_to_reload}")
            reload_result = self.load_model(model_to_reload)
            if reload_result.get("success"):
                logger.info(
                    f"[PROCESS_LIFECYCLE] 参数不匹配已自动修复，模型 {model_to_reload} 重新加载成功"
                )
            else:
                logger.error(
                    f"[PROCESS_LIFECYCLE] 参数不匹配修复失败 ({model_to_reload}): "
                    f"{reload_result.get('error')}"
                )


# 全局单例
model_manager = ModelManager()
