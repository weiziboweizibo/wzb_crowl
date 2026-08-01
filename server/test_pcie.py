"""检查 PCIe 链路速率（current vs max）并在 GPU 有负载时复测"""
import subprocess
import time

def run(cmd, timeout=10):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout.strip(), r.stderr.strip()

print("=" * 60)
print("PCIe 链路速率诊断")
print("=" * 60)

# 1. nvidia-smi 同时查 current 和 max
print("\n[1] nvidia-smi PCIe 链路（current 空闲态）")
rc, out, _ = run([
    "nvidia-smi",
    "--query-gpu=name,pcie.link.gen.current,pcie.link.width.current,pcie.link.gen.max,pcie.link.width.max",
    "--format=csv,noheader"
])
print(f"  GPU名称, 当前Gen, 当前宽度, 最大Gen, 最大宽度")
print(f"  {out}")

# 2. 用 GPUPCIe 通道带宽实测（需要 GPU 负载）
# 启动一个简单的 CUDA 负载：用 lms 加载模型时 GPU 会有 PCIe 流量
print("\n[2] 启动 GPU 负载（lms load qwythos）期间复测 PCIe ...")

# 后台启动一次模型加载
import threading
load_result = {}
def load_qwythos():
    t0 = time.time()
    rc, out, err = run([
        "/usr/local/bin/lms", "load", "-y",
        "--gpu", "max",
        "--context-length", "262144",
        "--identifier", "qwythos",
        "qwythos",
        "--ttl", "604800",
        "--parallel", "1",
    ], timeout=120)
    load_result["t"] = time.time() - t0
    load_result["rc"] = rc
    load_result["out"] = out

t = threading.Thread(target=load_qwythos)
t.start()

# 加载期间持续查询 PCIe 速率
print("  采样中...")
samples = []
for i in range(8):
    time.sleep(1)
    rc, out, _ = run([
        "nvidia-smi",
        "--query-gpu=pcie.link.gen.current,pcie.link.width.current,utilization.gpu,memory.used",
        "--format=csv,noheader,nounits"
    ])
    samples.append(out)
    print(f"  [{i+1}s] {out}")

t.join()
print(f"\n  模型加载总耗时: {load_result['t']:.2f}s, rc={load_result['rc']}")
if load_result["out"]:
    for line in load_result["out"].split("\n"):
        if line.strip():
            last = line.strip()
    print(f"  LM Studio 输出: {last[:120]}")

# 3. 卸载
print("\n[3] 卸载 qwythos ...")
run(["/usr/local/bin/lms", "unload", "--all"], timeout=30)
time.sleep(3)

# 4. 系统层面 lspci
print("\n[4] lspci 查看 GPU 的 PCIe 能力")
rc, out, _ = run(["lspci", "-vv", "-d", "10de:"])
# 只显示 LnkCap 和 LnkSta 相关行
in_gpu = False
for line in out.split("\n"):
    if "VGA compatible controller" in line or "3D controller" in line:
        in_gpu = True
        print(f"  {line}")
    elif in_gpu and (line.startswith("\t") or line.startswith("        ")):
        if "LnkCap" in line or "LnkSta" in line or "Subsystem" in line:
            print(f"  {line.strip()}")
    elif in_gpu and not line.startswith("\t") and not line.startswith(" "):
        in_gpu = False

# 5. 理论带宽换算
print("\n[5] 理论带宽对比")
print("  Gen2 x16:  8.0  GB/s (单向)")
print("  Gen3 x16:  16.0 GB/s (单向)")
print("  Gen4 x16:  32.0 GB/s (单向)")
print(f"  实测 dd 读 NVMe: 8.77 GB/s")
print(f"  Qwythos 权重 8.9GB 在 Gen4 x16 下理论传输: {8.9/32:.2f}s")
print(f"  Qwythos 权重 8.9GB 在 Gen2 x16 下理论传输: {8.9/8:.2f}s")
