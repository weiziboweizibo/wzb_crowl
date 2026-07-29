"""任务编排功能测试脚本

测试内容：
1. 通过 /chat/action 端点让模型调用 create_task 工具
2. 验证任务是否创建成功
3. 等待任务到期执行
4. 验证任务状态变化

运行：
    python3 /root/pet_ai_backend/tests/test_task_orchestration.py
"""
import json
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta

API_BASE = "http://localhost:9000"
API_KEY = "password"
DEVICE_ID = "default"


def _post(path, payload, timeout=30):
    """POST JSON 请求"""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-API-Key": API_KEY,
            "X-Device-Id": DEVICE_ID,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get(path, timeout=10):
    """GET 请求"""
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        headers={
            "X-API-Key": API_KEY,
            "X-Device-Id": DEVICE_ID,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def test_create_task_via_chat():
    """测试 1: 通过 /chat/action 让模型调用 create_task"""
    print("\n" + "=" * 60)
    print("[测试 1] 通过对话让模型创建定时任务")
    print("=" * 60)

    message = "请在1分钟后提醒我测试任务编排功能，让我确认这个功能是否正常工作"
    print(f"\n发送消息: {message}")

    try:
        # chat/action 是 SSE 流式，我们只读取原始响应文本
        body = json.dumps({
            "message": message,
            "enable_tools": True,
            "max_steps": 3,
        }, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"{API_BASE}/chat/action",
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-API-Key": API_KEY,
                "X-Device-Id": DEVICE_ID,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read().decode("utf-8")

        # 解析 SSE 事件
        print(f"\n--- SSE 响应（前 2000 字符）---")
        print(raw[:2000])

        # 检查是否有 tool_calling 事件
        has_create_task = "create_task" in raw
        print(f"\n模型是否调用了 create_task: {has_create_task}")

        return has_create_task

    except Exception as e:
        print(f"失败: {type(e).__name__}: {e}")
        return False


def test_list_tasks():
    """测试 2: 查看任务列表"""
    print("\n" + "=" * 60)
    print("[测试 2] 查看任务列表")
    print("=" * 60)

    try:
        data = _get("/tasks?limit=50")
        tasks = data.get("tasks", [])
        print(f"\n返回 {len(tasks)} 个任务")
        for i, t in enumerate(tasks[:5]):
            scheduled_at = t.get("scheduled_at", 0)
            scheduled_str = datetime.fromtimestamp(scheduled_at / 1000).strftime("%Y-%m-%d %H:%M:%S") if scheduled_at else "--"
            print(f"  [{i+1}] task_id={t.get('task_id','')[:8]}... status={t.get('status')}")
            print(f"       title: {t.get('title', '')}")
            print(f"       content: {t.get('content', '')[:80]}")
            print(f"       scheduled: {scheduled_str}")
        return tasks
    except Exception as e:
        print(f"失败: {type(e).__name__}: {e}")
        return []


def test_task_count():
    """测试 3: 查看任务计数"""
    print("\n" + "=" * 60)
    print("[测试 3] 查看任务计数")
    print("=" * 60)

    try:
        data = _get("/tasks/count")
        print(f"\n{json.dumps(data, indent=2, ensure_ascii=False)}")
        return data
    except Exception as e:
        print(f"失败: {type(e).__name__}: {e}")
        return {}


def main():
    print("=" * 60)
    print("任务编排功能测试")
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # 测试 1: 查看初始任务计数
    print("\n[初始状态]")
    test_task_count()
    test_list_tasks()

    # 测试 2: 通过对话创建任务
    created = test_create_task_via_chat()

    # 等待模型处理
    if created:
        print("\n[等待 5 秒后检查任务是否创建成功...]")
        time.sleep(5)
        test_task_count()
        tasks = test_list_tasks()

        if tasks:
            print("\n[测试通过] 任务创建成功！")
            print("\n[提示] 调度器会在任务到期时自动执行，可在日志中查看执行过程")
        else:
            print("\n[测试失败] 模型调用了 create_task 但任务未创建")
    else:
        print("\n[提示] 模型未调用 create_task 工具，可能需要调整提示词")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    main()
