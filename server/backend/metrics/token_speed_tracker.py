"""Token 生成速度追踪器

统计所有 LLM 模型调用的实时 token 生成速度：
  - 主模型（LM Studio qwen3.6）
  - UI-TARS（视觉执行器）
  - 记忆模型（用于记忆提取的小模型调用）
  - 嵌入模型（bge-m3，按字符近似估算）
  - OpenClaw 桥接（通过 CLI 调用，按字符估算）

设计：
  - 流式调用：start_stream → progress_stream（每个 chunk）→ end_stream
    在流式过程中可实时获取速度（estimated_tokens / elapsed_so_far）
  - 非流式调用：record_call（完成后一次性记录）
  - 保留最近 N 条已完成记录用于窗口速度计算
  - 统计输出速度（completion tokens）和输入速度（prompt tokens）

线程安全：使用 threading.RLock 保护内部数据。
"""
import threading
import time
from collections import deque
from typing import Optional, Dict, Any


# 默认保留最近 N 条记录用于计算窗口速度
DEFAULT_WINDOW = 30
# 超过此时间未更新的模型视为"空闲"
IDLE_THRESHOLD_SEC = 60.0
# 活跃流超过此时间未更新则清理
STALE_STREAM_SEC = 300.0


class _ActiveStream:
    """一个进行中的流式调用"""
    __slots__ = ("model", "start_ts", "last_update_ts", "estimated_tokens")

    def __init__(self, model: str):
        self.model = model
        self.start_ts = time.time()
        self.last_update_ts = self.start_ts
        self.estimated_tokens = 0  # 累积的估计 token 数（按 chunk 计数）


class _ModelStats:
    """单个模型的统计"""
    def __init__(self):
        # 最近 N 条已完成调用记录
        self.records: deque = deque(maxlen=DEFAULT_WINDOW)
        self.total_calls = 0
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_elapsed_sec = 0.0
        self.last_call_ts: float = 0.0

    def add(self, prompt_tokens: int, completion_tokens: int, elapsed_sec: float):
        """添加一次已完成调用的记录"""
        self.records.append({
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "elapsed_sec": elapsed_sec,
            "ts": time.time(),
        })
        self.total_calls += 1
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens
        self.total_elapsed_sec += elapsed_sec
        self.last_call_ts = time.time()

    @property
    def is_idle(self) -> bool:
        """是否空闲（超过 IDLE_THRESHOLD_SEC 无活跃流且无最近调用）"""
        if self.last_call_ts == 0:
            return True
        return (time.time() - self.last_call_ts) > IDLE_THRESHOLD_SEC

    def to_dict(self, active_streams: list) -> Dict[str, Any]:
        """返回统计信息

        Args:
            active_streams: 该模型当前活跃的流列表
        """
        avg_speed = (self.total_completion_tokens / self.total_elapsed_sec) if self.total_elapsed_sec > 0 else 0.0
        avg_input_speed = (self.total_prompt_tokens / self.total_elapsed_sec) if self.total_elapsed_sec > 0 else 0.0

        # 窗口速度（已完成调用的最近窗口）
        sum_comp = sum(r["completion_tokens"] for r in self.records)
        sum_prompt = sum(r["prompt_tokens"] for r in self.records)
        sum_elapsed = sum(r["elapsed_sec"] for r in self.records)
        window_speed = (sum_comp / sum_elapsed) if sum_elapsed > 0 else 0.0
        window_input_speed = (sum_prompt / sum_elapsed) if sum_elapsed > 0 else 0.0

        # 实时速度（来自活跃流）
        now = time.time()
        realtime_speed = 0.0
        is_streaming = False
        for s in active_streams:
            elapsed = now - s.start_ts
            if elapsed > 0:
                realtime_speed += s.estimated_tokens / elapsed
            is_streaming = True

        # 当前速度：有活跃流时用实时速度，否则用窗口速度
        current_speed = realtime_speed if is_streaming else window_speed
        current_input_speed = window_input_speed if not is_streaming else 0.0

        return {
            "total_calls": self.total_calls,
            "total_prompt_tokens": self.total_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_elapsed_sec": round(self.total_elapsed_sec, 2),
            "avg_speed": round(avg_speed, 2),
            "avg_input_speed": round(avg_input_speed, 2),
            "current_speed": round(current_speed, 2),
            "current_input_speed": round(current_input_speed, 2),
            "realtime_speed": round(realtime_speed, 2),
            "window_speed": round(window_speed, 2),
            "is_idle": self.is_idle and not is_streaming,
            "is_streaming": is_streaming,
            "last_call_ts": self.last_call_ts,
            "window_records": len(self.records),
            "active_streams": len(active_streams),
        }


class TokenSpeedTracker:
    """全局 Token 速度追踪器（单例）"""

    def __init__(self):
        self._lock = threading.RLock()
        self._models: Dict[str, _ModelStats] = {}
        # 全局已完成记录（所有模型合并）
        self._global_records: deque = deque(maxlen=DEFAULT_WINDOW * 3)
        # 活跃流：stream_id -> _ActiveStream
        self._active_streams: Dict[str, _ActiveStream] = {}
        self._stream_counter = 0
        # 全局累计
        self._global_total_calls = 0
        self._global_total_prompt = 0
        self._global_total_completion = 0
        self._global_total_elapsed = 0.0

    # ============================================
    # 流式调用追踪
    # ============================================

    def start_stream(self, model: str) -> str:
        """开始追踪一个流式调用。返回 stream_id。

        Args:
            model: 模型标识

        Returns:
            stream_id: 用于后续 progress_stream / end_stream 调用
        """
        if not model:
            model = "unknown"
        with self._lock:
            self._stream_counter += 1
            stream_id = str(self._stream_counter)
            self._active_streams[stream_id] = _ActiveStream(model)
            if model not in self._models:
                self._models[model] = _ModelStats()
            return stream_id

    def progress_stream(self, stream_id: str, delta_tokens: int = 1):
        """更新流式进度（每个 chunk 调用一次）

        Args:
            stream_id: start_stream 返回的 ID
            delta_tokens: 本次增量 token 数（默认 1，因为每个 SSE chunk ≈ 1 token）
        """
        with self._lock:
            stream = self._active_streams.get(stream_id)
            if stream:
                stream.estimated_tokens += delta_tokens
                stream.last_update_ts = time.time()

    def end_stream(
        self,
        stream_id: str,
        model: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        elapsed_sec: float = 0.0,
    ):
        """结束一个流式调用，记录最终统计数据

        Args:
            stream_id: start_stream 返回的 ID
            model: 模型标识
            prompt_tokens: 输入 token 数（来自 usage）
            completion_tokens: 输出 token 数（来自 usage）
            elapsed_sec: 总耗时（秒）
        """
        if not model:
            model = "unknown"
        with self._lock:
            self._active_streams.pop(stream_id, None)
            if model not in self._models:
                self._models[model] = _ModelStats()
            self._models[model].add(prompt_tokens, completion_tokens, elapsed_sec)

            # 全局记录
            if completion_tokens > 0 or prompt_tokens > 0:
                self._global_records.append({
                    "model": model,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "elapsed_sec": elapsed_sec,
                    "ts": time.time(),
                })
            self._global_total_calls += 1
            self._global_total_prompt += prompt_tokens
            self._global_total_completion += completion_tokens
            self._global_total_elapsed += elapsed_sec

    # ============================================
    # 非流式调用追踪
    # ============================================

    def record_call(
        self,
        model: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        elapsed_sec: float = 0.0,
    ):
        """记录一次非流式模型调用（完成后一次性记录）

        Args:
            model: 模型标识
            prompt_tokens: 输入 token 数
            completion_tokens: 输出 token 数
            elapsed_sec: 调用耗时（秒）
        """
        if not model:
            model = "unknown"
        with self._lock:
            if model not in self._models:
                self._models[model] = _ModelStats()
            self._models[model].add(prompt_tokens, completion_tokens, elapsed_sec)

            if completion_tokens > 0 or prompt_tokens > 0:
                self._global_records.append({
                    "model": model,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "elapsed_sec": elapsed_sec,
                    "ts": time.time(),
                })
            self._global_total_calls += 1
            self._global_total_prompt += prompt_tokens
            self._global_total_completion += completion_tokens
            self._global_total_elapsed += elapsed_sec

    def record_call_by_chars(
        self,
        model: str,
        text_length: int,
        elapsed_sec: float,
        chars_per_token: float = 1.8,
    ):
        """通过字符数估算 token 数（用于嵌入模型/OpenClaw 等无 token 统计的场景）"""
        if elapsed_sec <= 0 or text_length <= 0:
            return
        estimated_tokens = max(1, int(text_length / chars_per_token))
        self.record_call(model, 0, estimated_tokens, elapsed_sec)

    # ============================================
    # 统计查询
    # ============================================

    def _cleanup_stale_streams(self):
        """清理超时的活跃流（防止异常退出未调用 end_stream）"""
        now = time.time()
        stale_ids = [
            sid for sid, s in self._active_streams.items()
            if (now - s.last_update_ts) > STALE_STREAM_SEC
        ]
        for sid in stale_ids:
            s = self._active_streams.pop(sid)
            # 尝试记录为已完成（使用估计值）
            elapsed = now - s.start_ts
            if s.model not in self._models:
                self._models[s.model] = _ModelStats()
            self._models[s.model].add(0, s.estimated_tokens, elapsed)

    def get_stats(self) -> Dict[str, Any]:
        """返回所有模型的统计信息 + 全局汇总"""
        with self._lock:
            self._cleanup_stale_streams()

            now = time.time()

            # 按模型分组活跃流
            model_active_streams: Dict[str, list] = {}
            total_active = 0
            total_realtime_speed = 0.0
            for sid, s in self._active_streams.items():
                if s.model not in model_active_streams:
                    model_active_streams[s.model] = []
                model_active_streams[s.model].append(s)
                total_active += 1
                elapsed = now - s.start_ts
                if elapsed > 0:
                    total_realtime_speed += s.estimated_tokens / elapsed

            # 全局窗口速度（已完成调用）
            if self._global_records:
                recent = [r for r in self._global_records if (now - r["ts"]) < 120.0]
                if recent:
                    sum_comp = sum(r["completion_tokens"] for r in recent)
                    sum_prompt = sum(r["prompt_tokens"] for r in recent)
                    sum_elapsed = sum(r["elapsed_sec"] for r in recent)
                    global_window_speed = (sum_comp / sum_elapsed) if sum_elapsed > 0 else 0.0
                    global_window_input_speed = (sum_prompt / sum_elapsed) if sum_elapsed > 0 else 0.0
                    if len(recent) >= 2:
                        window_duration = now - recent[0]["ts"]
                        global_wall_speed = (sum_comp / window_duration) if window_duration > 0 else 0.0
                    else:
                        global_wall_speed = global_window_speed
                else:
                    global_window_speed = 0.0
                    global_window_input_speed = 0.0
                    global_wall_speed = 0.0
            else:
                global_window_speed = 0.0
                global_window_input_speed = 0.0
                global_wall_speed = 0.0

            # 全局实时速度（活跃流 + 窗口）
            if total_active > 0:
                current_speed_wall = total_realtime_speed
            else:
                current_speed_wall = global_wall_speed

            # 全局平均速度（生命周期）
            avg_speed = (self._global_total_completion / self._global_total_elapsed) if self._global_total_elapsed > 0 else 0.0
            avg_input_speed = (self._global_total_prompt / self._global_total_elapsed) if self._global_total_elapsed > 0 else 0.0

            # 当前输入速度
            current_input_speed = global_window_input_speed if total_active == 0 else 0.0

            # 各模型统计
            models_info = {}
            any_active = False
            for name, stats in self._models.items():
                active = model_active_streams.get(name, [])
                info = stats.to_dict(active)
                models_info[name] = info
                if not info["is_idle"]:
                    any_active = True

            return {
                "global": {
                    "current_speed_wall": round(current_speed_wall, 2),
                    "current_speed_total": round(global_window_speed, 2),
                    "realtime_speed": round(total_realtime_speed, 2),
                    "avg_speed": round(avg_speed, 2),
                    "current_input_speed": round(current_input_speed, 2),
                    "avg_input_speed": round(avg_input_speed, 2),
                    "total_calls": self._global_total_calls,
                    "total_prompt_tokens": self._global_total_prompt,
                    "total_completion_tokens": self._global_total_completion,
                    "total_elapsed_sec": round(self._global_total_elapsed, 2),
                    "any_active": any_active,
                    "active_streams": total_active,
                    "window_records": len(self._global_records),
                },
                "models": models_info,
                "timestamp": time.time(),
            }

    def reset(self):
        """清空所有统计"""
        with self._lock:
            self._models.clear()
            self._global_records.clear()
            self._active_streams.clear()
            self._global_total_calls = 0
            self._global_total_prompt = 0
            self._global_total_completion = 0
            self._global_total_elapsed = 0.0


# 全局单例
_token_speed_tracker: Optional[TokenSpeedTracker] = None
_tracker_lock = threading.Lock()


def get_token_speed_tracker() -> TokenSpeedTracker:
    """获取 Token 速度追踪器单例"""
    global _token_speed_tracker
    if _token_speed_tracker is None:
        with _tracker_lock:
            if _token_speed_tracker is None:
                _token_speed_tracker = TokenSpeedTracker()
    return _token_speed_tracker
