"""诊断模型加载各阶段耗时，找出真正瓶颈

测试场景：
1. 场景A：page cache 命中（正常情况，文件已在 RAM）
2. 场景B：清空 page cache（模拟首次从硬盘读）
对比两者时间差，即可知道文件读取是否是瓶颈。
"""
import subprocess
import time
import os
import sys

LMSTUDIO = "/usr/local/bin/lms"
QWYTHOS_FILE = "/root/models/Qwythos/Qwythos-9B-Claude-Mythos-5-1M-Q8_0.gguf"


def run(cmd, timeout=120):
    """运行命令，返回 (耗时, returncode, stdout)"""
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return time.time() - t0, r.returncode, r.stdout.strip()
    except Exception as e:
        return time.time() - t0, -1, str(e)


def get_file_cache_pages(filepath):
    """使用 fincore（mincore）统计文件在 page cache 中的字节数"""
    try:
        # 用 python 直接调用 mincore
        import ctypes
        import ctypes.util
        libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)

        fd = os.open(filepath, os.O_RDONLY)
        try:
            fsize = os.fstat(fd).st_size
            page_size = os.sysconf("SC_PAGE_SIZE")
            num_pages = (fsize + page_size - 1) // page_size
            vec = (ctypes.c_char * num_pages)()
            # posix_fadvise + mincore
            retval = libc.mincore(
                ctypes.c_void_p(0),  # 不会用，直接用 syscall
                ctypes.c_size_t(fsize),
                vec,
            )
            # mincore 需要文件已 mmap，这里改用 fincore 命令或 /proc
            os.close(fd)
        except Exception:
            os.close(fd)
        return None
    except Exception:
        return None


def get_cached_bytes_simple(filepath):
    """简单方法：用 fincore 命令（如果有）或 /proc 减法"""
    # 尝试 fincore
    rc = subprocess.run(["which", "fincore"], capture_output=True, text=True)
    if rc.returncode == 0:
        r = subprocess.run(["fincore", filepath], capture_output=True, text=True)
        return r.stdout
    return "fincore 未安装"


def lms_ps():
    """获取已加载模型"""
    t, rc, out = run([LMSTUDIO, "ps", "--json"], timeout=10)
    if rc == 0:
        import json
        try:
            data = json.loads(out)
            models = data if isinstance(data, list) else data.get("models", [])
            return [m.get("identifier", "") for m in models]
        except Exception:
            pass
    return []


def lms_unload_all():
    """卸载所有模型"""
    t, rc, out = run([LMSTUDIO, "unload", "--all"], timeout=30)
    # 等待进程退出
    time.sleep(3)
    # 强制清理残留
    subprocess.run(["pkill", "-9", "-f", "llama-server"], capture_output=True)
    time.sleep(2)
    return t, rc


def lms_load_qwythos():
    """加载 Qwythos，返回 (总耗时, LM Studio报告的加载时间)"""
    t, rc, out = run([
        LMSTUDIO, "load", "-y",
        "--gpu", "max",
        "--context-length", "262144",
        "--identifier", "qwythos",
        "qwythos",
        "--ttl", "604800",
        "--parallel", "1",
    ], timeout=120)

    # 解析 LM Studio 输出的加载时间，如 "Model loaded successfully in 9.73s"
    reported = None
    for line in out.split("\n"):
        if "loaded successfully" in line.lower() or "loaded" in line.lower():
            import re
            m = re.search(r"in ([\d.]+)s", line)
            if m:
                reported = float(m.group(1))
            break
    return t, rc, out, reported


def main():
    print("=" * 60)
    print("模型加载耗时诊断")
    print("=" * 60)

    # 注意：此脚本会清空 page cache 并 kill llama-server，
    # 必须先停止后端服务（petfox-backend）再运行，测完由外部重启。
    # 确保 LM Studio daemon 运行
    run([LMSTUDIO, "daemon", "start"], timeout=10)
    time.sleep(2)

    # 检查 GPU 信息
    print("\n[GPU 信息]")
    _, _, gpu_out = run(["nvidia-smi", "--query-gpu=name,memory.total,pcie.link.gen.current,pcie.link.width.current",
                         "--format=csv,noheader"], timeout=10)
    print(f"  {gpu_out}")

    # === 场景A：page cache 命中（先读一次文件填充 cache）===
    print("\n[准备] 先用 dd 读取文件填充 page cache...")
    t_read, _, _ = run(["dd", f"if={QWYTHOS_FILE}", "of=/dev/null", "bs=1M"], timeout=60)
    print(f"  dd 读取 8.9GB 完成: {t_read:.2f}s (速度 {8.9/t_read:.2f} GB/s)")

    # 卸载所有模型
    print("\n[准备] 卸载所有模型...")
    lms_unload_all()
    print(f"  当前已加载: {lms_ps()}")

    # === 场景A：page cache 命中 ===
    print("\n[场景A] page cache 命中 - 加载 Qwythos...")
    t_total_a, rc_a, out_a, reported_a = lms_load_qwythos()
    print(f"  lms load 命令总耗时: {t_total_a:.2f}s")
    print(f"  LM Studio 报告加载时间: {reported_a}s")
    print(f"  returncode: {rc_a}")
    if "successfully" in out_a.lower():
        # 取最后一行
        for line in out_a.split("\n"):
            if line.strip():
                last = line.strip()
        print(f"  输出: {last[:150]}")

    # 卸载
    print("\n  卸载...")
    lms_unload_all()

    # === 场景B：清空 page cache ===
    print("\n[场景B] 清空 page cache 后加载 Qwythos...")
    print("  执行 echo 3 > /proc/sys/vm/drop_caches ...")
    t_drop, rc_drop, _ = run(["sh", "-c", "echo 3 > /proc/sys/vm/drop_caches"], timeout=10)
    print(f"  drop_caches 耗时: {t_drop:.2f}s, rc={rc_drop}")

    # 验证 cache 已清空
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("Cached:"):
                print(f"  当前 Cached: {line.split()[1]} kB")
                break

    t_total_b, rc_b, out_b, reported_b = lms_load_qwythos()
    print(f"  lms load 命令总耗时: {t_total_b:.2f}s")
    print(f"  LM Studio 报告加载时间: {reported_b}s")
    print(f"  returncode: {rc_b}")
    if "successfully" in out_b.lower():
        for line in out_b.split("\n"):
            if line.strip():
                last = line.strip()
        print(f"  输出: {last[:150]}")

    # === 对比 ===
    print("\n" + "=" * 60)
    print("对比结果")
    print("=" * 60)
    print(f"场景A (cache命中): 总耗时 {t_total_a:.2f}s, LM Studio报告 {reported_a}s")
    print(f"场景B (清空cache): 总耗时 {t_total_b:.2f}s, LM Studio报告 {reported_b}s")
    if reported_a and reported_b:
        diff = reported_b - reported_a
        print(f"时间差: {diff:.2f}s (正值=清空cache更慢，即文件读取有影响)")
        if diff < 2:
            print("结论：文件读取【不是】瓶颈，瓶颈在 GPU 传输/引擎初始化")
        else:
            print(f"结论：文件读取有影响，占 {diff:.2f}s")
    print(f"\ndd 读取速度: {8.9/t_read:.2f} GB/s (NVMe SSD 基准)")

    # 恢复：重新填充 cache 并卸载模型（让后端自己管理）
    print("\n[恢复] 卸载 Qwythos，让后端管理主模型...")
    lms_unload_all()
    # 重新填充 cache
    run(["dd", f"if={QWYTHOS_FILE}", "of=/dev/null", "bs=1M"], timeout=60)
    print("完成")


if __name__ == "__main__":
    main()
