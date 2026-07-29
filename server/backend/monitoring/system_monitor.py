"""系统资源监控：CPU、内存、硬盘、网络、GPU、显存、进程资源。

依赖：psutil（必需）、pynvml（可选，GPU 监控）。
所有采集均做优雅降级：依赖缺失时返回可用部分，不抛异常。

准确性设计（核心）：
  psutil 的 cpu_percent 基于全局时间差，并发/重复调用会互相干扰导致数值跳变。
  因此采用"后台统一采样线程 + 请求时只读缓存"模式：
    - 后台线程每 1 秒统一采样系统 CPU、后端进程 CPU、磁盘 IO、网络
    - 请求时只读取缓存值，不调用任何阻塞/差分 API，保证即时且准确

具体性增强：
  - GPU：遍历所有设备，返回型号/利用率/显存/温度/风扇/功耗
  - 进程：返回运行时长、线程数、IO 读写
  - 磁盘：增加读写速度
  - CPU：增加每核占用分布
  - 网络：加锁保护差分计算，避免并发竞争

说明：服务器端无前端 Electron 进程，Crowl 整体即为后端进程本身。
"""
import os
import threading
import time
from collections import deque
from typing import Any, Dict, List, Optional

from safety import get_logger

logger = get_logger("monitor.system")

try:
    import psutil
    PSUTIL_AVAILABLE = True
    # 初始化 CPU 基线，避免首次 psutil.cpu_percent 返回 0.0
    try:
        psutil.cpu_percent(interval=0.0)
    except Exception:
        pass
except Exception:
    PSUTIL_AVAILABLE = False
    psutil = None  # type: ignore

try:
    import pynvml  # nvidia-ml-py
    PYNVML_AVAILABLE = True
except Exception:
    PYNVML_AVAILABLE = False
    pynvml = None  # type: ignore

# NVML 单例
_nvml_initialized = False
_gpu_handles: List[Any] = []  # 多 GPU 句柄列表
_gpu_init_error = ""

# ---- 后台统一采样缓存 ----
_system_cpu_percent: float = 0.0
_system_cpu_per_cpu: List[float] = []
_backend_process: Optional["psutil.Process"] = None
_backend_process_cpu_percent: float = 0.0
_backend_process_lock = threading.Lock()

# 网络 / 磁盘 IO 差分采样（加锁保护，避免并发竞争导致 dt 不准）
_net_lock = threading.Lock()
_last_net: Optional[tuple] = None  # (timestamp, bytes_sent, bytes_recv)
_disk_io_lock = threading.Lock()
_last_disk_io: Optional[tuple] = None  # (timestamp, read_bytes, write_bytes)
_disk_read_speed_mb: float = 0.0
_disk_write_speed_mb: float = 0.0
_net_send_speed_kbps: float = 0.0
_net_recv_speed_kbps: float = 0.0

_sampler_running = False
_sampler_lock = threading.Lock()

# 60 点历史缓冲（最近 60 次采样的系统资源数据，供趋势迷你图使用）
_HISTORY_MAX = 60
_history_buffer: deque = deque(maxlen=_HISTORY_MAX)
_history_lock = threading.Lock()


def _ensure_sampler() -> None:
    """启动后台统一采样线程（仅一次）。

    统一采样系统 CPU、后端进程 CPU、磁盘 IO、网络速率，
    保证 psutil.cpu_percent 基于单一时间线，数值准确不跳变。
    """
    global _sampler_running
    with _sampler_lock:
        if _sampler_running:
            return
        _sampler_running = True

    def _sampler() -> None:
        global _system_cpu_percent, _system_cpu_per_cpu
        global _backend_process_cpu_percent, _disk_read_speed_mb, _disk_write_speed_mb
        global _net_send_speed_kbps, _net_recv_speed_kbps
        global _last_net, _last_disk_io

        while True:
            try:
                # ---- 系统整体 CPU + 每核 CPU（非阻塞，基于上次采样差分）----
                _system_cpu_percent = round(psutil.cpu_percent(interval=None), 1)
                try:
                    per = psutil.cpu_percent(interval=None, percpu=True)
                    _system_cpu_per_cpu = [round(x, 1) for x in per]
                except Exception:
                    pass

                # ---- 后端进程 CPU ----
                try:
                    with _backend_process_lock:
                        global _backend_process
                        if _backend_process is None:
                            _backend_process = psutil.Process()
                        proc = _backend_process
                    _backend_process_cpu_percent = round(proc.cpu_percent(interval=None), 1)
                except Exception as e:
                    logger.debug(f"[Monitor] 后端进程 CPU 采样异常: {e}")

                # ---- 网络速率差分（加锁）----
                try:
                    net = psutil.net_io_counters()
                    now = time.time()
                    with _net_lock:
                        if _last_net:
                            dt = max(now - _last_net[0], 0.001)
                            _net_send_speed_kbps = round(max((net.bytes_sent - _last_net[1]) / dt, 0.0) / 1024, 1)
                            _net_recv_speed_kbps = round(max((net.bytes_recv - _last_net[2]) / dt, 0.0) / 1024, 1)
                        _last_net = (now, net.bytes_sent, net.bytes_recv)
                except Exception as e:
                    logger.debug(f"[Monitor] 网络采样异常: {e}")

                # ---- 磁盘 IO 速度差分（加锁）----
                try:
                    dio = psutil.disk_io_counters()
                    now = time.time()
                    with _disk_io_lock:
                        if _last_disk_io and dio:
                            dt = max(now - _last_disk_io[0], 0.001)
                            _disk_read_speed_mb = round(max((dio.read_bytes - _last_disk_io[1]) / dt, 0.0) / 1024 / 1024, 2)
                            _disk_write_speed_mb = round(max((dio.write_bytes - _last_disk_io[2]) / dt, 0.0) / 1024 / 1024, 2)
                        if dio:
                            _last_disk_io = (now, dio.read_bytes, dio.write_bytes)
                except Exception as e:
                    logger.debug(f"[Monitor] 磁盘 IO 采样异常: {e}")
            except Exception as e:
                logger.warning(f"[Monitor] 采样循环异常: {e}")
            finally:
                try:
                    time.sleep(1.0)
                except Exception:
                    pass

    t = threading.Thread(target=_sampler, name="system-sampler", daemon=True)
    t.start()
    logger.info("[Monitor] 系统资源后台统一采样线程已启动（系统CPU/后端进程/磁盘IO/网络）")


def _init_nvml() -> None:
    """初始化 NVML（仅一次），枚举所有 GPU 设备，失败则记录原因。"""
    global _nvml_initialized, _gpu_handles, _gpu_init_error
    if _nvml_initialized or not PYNVML_AVAILABLE:
        return
    _nvml_initialized = True
    try:
        pynvml.nvmlInit()
        count = pynvml.nvmlDeviceGetCount()
        _gpu_handles = [pynvml.nvmlDeviceGetHandleByIndex(i) for i in range(count)]
        logger.info(f"[Monitor] NVML 初始化成功，检测到 {count} 个 GPU 设备")
    except Exception as e:
        _gpu_init_error = str(e)[:300]
        _gpu_handles = []
        logger.warning(f"[Monitor] NVML 初始化失败: {e}")


def _bytes_to_mb(b: float) -> float:
    """字节转 MB。"""
    return round(b / 1024 / 1024, 1)


def _collect_gpu_info() -> List[Dict[str, Any]]:
    """采集所有 GPU 的详细信息（型号/利用率/显存/温度/风扇/功耗）。"""
    gpus: List[Dict[str, Any]] = []
    if not _gpu_handles:
        return gpus
    for idx, handle in enumerate(_gpu_handles):
        try:
            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
            mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
            try:
                temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
            except Exception:
                temp = None
            try:
                name = pynvml.nvmlDeviceGetName(handle)
                if isinstance(name, bytes):
                    name = name.decode("utf-8", errors="ignore")
            except Exception:
                name = f"GPU {idx}"
            try:
                fan = pynvml.nvmlDeviceGetFanSpeed(handle)
            except Exception:
                fan = None
            try:
                power = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # mW -> W
            except Exception:
                power = None
            try:
                power_limit = pynvml.nvmlDeviceGetPowerManagementLimit(handle) / 1000.0
            except Exception:
                power_limit = None
            gpus.append({
                "index": idx,
                "name": name,
                "gpu_percent": util.gpu,
                "memory_total_mb": _bytes_to_mb(mem.total),
                "memory_used_mb": _bytes_to_mb(mem.used),
                "memory_percent": round(mem.used / mem.total * 100, 1) if mem.total else 0.0,
                "temperature": temp,
                "fan_speed": fan,
                "power_usage_w": round(power, 1) if power is not None else None,
                "power_limit_w": round(power_limit, 1) if power_limit is not None else None,
            })
        except Exception as e:
            logger.debug(f"[Monitor] GPU {idx} 采集失败: {e}")
            gpus.append({"index": idx, "name": f"GPU {idx}", "error": str(e)[:200]})
    return gpus


def _collect_process_details(proc: "psutil.Process") -> Dict[str, Any]:
    """采集进程详细信息：运行时长、线程数、IO 读写、命令行。"""
    info: Dict[str, Any] = {}
    try:
        info["create_time"] = int(proc.create_time())
        info["uptime_sec"] = round(time.time() - info["create_time"], 0)
    except Exception:
        info["create_time"] = 0
        info["uptime_sec"] = 0
    try:
        info["num_threads"] = proc.num_threads()
    except Exception:
        info["num_threads"] = 0
    try:
        ioc = proc.io_counters()
        info["io_read_mb"] = _bytes_to_mb(ioc.read_bytes)
        info["io_write_mb"] = _bytes_to_mb(ioc.write_bytes)
    except Exception:
        info["io_read_mb"] = 0.0
        info["io_write_mb"] = 0.0
    try:
        info["cmdline"] = " ".join(proc.cmdline()[:8])[:200]
    except Exception:
        info["cmdline"] = ""
    return info


def get_system_stats() -> Dict[str, Any]:
    """采集系统级资源 + GPU + 进程资源，供 /monitor/system 端点使用。

    所有 CPU / 网络速率 / 磁盘 IO 速度均读取后台采样缓存，不阻塞事件循环，数值准确。
    GPU / 内存 / 磁盘占用 / 进程详情为即时采集（NVML 与 psutil 内存查询很快）。

    返回结构：
        {
            "psutil_available", "pynvml_available", "gpu_error",
            "system": {
                "cpu_percent", "cpu_count", "cpu_percpu",
                "memory_total_mb", "memory_used_mb", "memory_percent",
                "disk_total_mb", "disk_used_mb", "disk_percent",
                "disk_read_speed_mb", "disk_write_speed_mb",
                "net_send_speed_kbps", "net_recv_speed_kbps",
                "load_avg"
            },
            "gpus": [{ index, name, gpu_percent, memory_*, temperature, fan_speed, power_* }],
            "gpu": <gpus[0] 兼容旧字段> | None,
            "backend_process": { pid, name, cpu_percent, memory_mb, create_time, uptime_sec, num_threads, io_* },
            "frontend_processes": [],  # 服务器端无前端进程
            "pet_total": { process_count, cpu_percent, cpu_raw_sum, memory_mb },
            "timestamp": "YYYY-MM-DD HH:MM:SS"
        }
    """
    result: Dict[str, Any] = {
        "psutil_available": PSUTIL_AVAILABLE,
        "pynvml_available": PYNVML_AVAILABLE,
        "gpu_error": _gpu_init_error,
        "system": {},
        "gpus": [],
        "gpu": None,
        "backend_process": {},
        "frontend_processes": [],
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if not PSUTIL_AVAILABLE:
        return result

    # 启动后台统一采样（仅一次）
    _ensure_sampler()

    # ---- 系统级 CPU / 内存 / 硬盘 / 网络 / 磁盘IO（读缓存 + 即时采集）----
    try:
        vm = psutil.virtual_memory()
        try:
            disk_path = os.path.splitdrive(os.path.abspath(__file__))[0] or os.sep
            disk = psutil.disk_usage(disk_path + os.sep)
        except Exception:
            disk = psutil.disk_usage(os.sep)

        result["system"] = {
            "cpu_percent": _system_cpu_percent,
            "cpu_count": psutil.cpu_count() or 0,
            "cpu_percpu": list(_system_cpu_per_cpu),
            "memory_total_mb": _bytes_to_mb(vm.total),
            "memory_used_mb": _bytes_to_mb(vm.used),
            "memory_percent": vm.percent,
            "disk_total_mb": _bytes_to_mb(disk.total),
            "disk_used_mb": _bytes_to_mb(disk.used),
            "disk_percent": disk.percent,
            "disk_read_speed_mb": _disk_read_speed_mb,
            "disk_write_speed_mb": _disk_write_speed_mb,
            "net_send_speed_kbps": _net_send_speed_kbps,
            "net_recv_speed_kbps": _net_recv_speed_kbps,
        }
        # 系统负载（POSIX），Windows 无此概念则省略
        try:
            result["system"]["load_avg"] = list(os.getloadavg())
        except (AttributeError, OSError):
            pass
    except Exception as e:
        logger.warning(f"[Monitor] 系统级采集失败: {e}")

    # ---- GPU / 显存（所有设备）----
    _init_nvml()
    try:
        gpus = _collect_gpu_info()
        result["gpus"] = gpus
        # 兼容旧字段：取第一个 GPU
        result["gpu"] = gpus[0] if gpus else None
    except Exception as e:
        result["gpu_error"] = str(e)[:300]

    # ---- 后端进程 ----
    try:
        with _backend_process_lock:
            global _backend_process
            if _backend_process is None:
                _backend_process = psutil.Process()
            proc = _backend_process
        bp_details = _collect_process_details(proc)
        result["backend_process"] = {
            "pid": proc.pid,
            "name": proc.name(),
            "cpu_percent": _backend_process_cpu_percent,
            "memory_mb": _bytes_to_mb(proc.memory_info().rss),
            **bp_details,
        }
        # 服务器端没有前端进程，Crowl 整体即为后端进程
        bp = result["backend_process"]
        result["pet_total"] = {
            "cpu_percent": bp.get("cpu_percent", 0),
            "cpu_raw_sum": bp.get("cpu_percent", 0),
            "memory_mb": bp.get("memory_mb", 0),
            "process_count": 1,
        }
        result["frontend_processes"] = []
    except Exception as e:
        logger.warning(f"[Monitor] 后端进程采集失败: {e}")

    # ---- 写入历史缓冲 ----
    if result["system"]:
        with _history_lock:
            _history_buffer.append({
                "timestamp": result["timestamp"],
                "cpu_percent": result["system"].get("cpu_percent", 0),
                "memory_percent": result["system"].get("memory_percent", 0),
                "disk_percent": result["system"].get("disk_percent", 0),
                "gpu_percent": result["gpu"].get("gpu_percent") if result.get("gpu") else None,
                "gpu_memory_percent": result["gpu"].get("memory_percent") if result.get("gpu") else None,
                "pet_cpu_percent": result.get("pet_total", {}).get("cpu_percent", 0),
                "pet_memory_mb": result.get("pet_total", {}).get("memory_mb", 0),
            })

    return result


def get_history() -> List[Dict[str, Any]]:
    """获取最近 60 次采样的历史数据（环形缓冲），供趋势迷你图使用。"""
    with _history_lock:
        return list(_history_buffer)


class SystemMonitor:
    """系统监控类（对函数式接口的封装，提供面向对象调用方式）

    使用：
        monitor = SystemMonitor()
        stats = monitor.get_stats()
        history = monitor.get_history()

    说明：
        - 内部调用模块级 get_system_stats() 和 get_history() 函数
        - 所有实例共享同一份 NVML 单例和历史缓冲
        - 提供实例方法以兼容面向对象风格的调用
    """

    def __init__(self):
        """初始化系统监控器（不立即初始化 NVML，首次采集时按需初始化）"""
        self._initialized = True
        logger.debug("[SystemMonitor] 实例已创建（NVML 将按需初始化）")

    @property
    def psutil_available(self) -> bool:
        """psutil 是否可用"""
        return PSUTIL_AVAILABLE

    @property
    def pynvml_available(self) -> bool:
        """pynvml 是否可用"""
        return PYNVML_AVAILABLE

    def get_stats(self) -> Dict[str, Any]:
        """采集一次系统资源数据（CPU/内存/磁盘/网络/GPU/进程）

        Returns:
            与 get_system_stats() 返回值相同的数据结构
        """
        try:
            return get_system_stats()
        except Exception as e:
            logger.error(f"[SystemMonitor.get_stats] 采集失败: {type(e).__name__}: {e}")
            return {
                "psutil_available": PSUTIL_AVAILABLE,
                "pynvml_available": PYNVML_AVAILABLE,
                "gpu_error": str(e)[:300],
                "system": {},
                "gpus": [],
                "gpu": None,
                "backend_process": {},
                "frontend_processes": [],
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            }

    def get_history(self) -> List[Dict[str, Any]]:
        """获取最近 60 次采样的历史数据（环形缓冲）"""
        return get_history()

    def clear_history(self) -> None:
        """清空历史缓冲"""
        with _history_lock:
            _history_buffer.clear()
        logger.info("[SystemMonitor.clear_history] 历史缓冲已清空")


# 模块级单例（供调用方使用）
system_monitor = SystemMonitor()
