"""测试加载模型"""
import subprocess

cmd = (
    "curl -s --max-time 300 -X POST "
    "-H 'Authorization: Bearer password' "
    "-H 'Content-Type: application/json' "
    "-d '{\"model\":\"qwen3.6\"}' "
    "http://localhost:9000/admin/load"
)
proc = subprocess.run(
    ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=30",
     "root@XXX.XX.XX.XX", cmd],
    capture_output=True, text=True, timeout=330
)
print("rc:", proc.returncode)
print("stdout:", proc.stdout[:500])
print("stderr:", proc.stderr[:200])
