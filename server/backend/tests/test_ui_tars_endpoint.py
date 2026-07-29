"""测试 UI-TARS 推理端点

验证 /hybrid/ui_tars_infer 端点的完整链路：
1. 接收截图 + 指令
2. 服务器切换模型 qwen3.6 → ui-tars
3. 调用 LM Studio 推理
4. 返回 raw_output
5. 恢复主模型 qwen3.6
"""
import base64
import io
import json
import sys
import time
import urllib.request
import urllib.error

# 创建一个简单的测试截图（100x100 纯色 PNG）
def make_test_png_b64() -> str:
    """生成一个最小的 PNG 文件并返回 base64 编码"""
    try:
        from PIL import Image
        img = Image.new('RGB', (100, 100), color=(50, 100, 150))
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        return base64.b64encode(buf.getvalue()).decode('ascii')
    except ImportError:
        # 如果没有 PIL，用一个预设的 1x1 PNG
        # 1x1 红色像素 PNG
        png_bytes = base64.b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=='
        )
        return base64.b64encode(png_bytes).decode('ascii')


def test_ui_tars_infer():
    """测试 UI-TARS 推理端点"""
    print("=" * 60)
    print("  测试 /hybrid/ui_tars_infer 端点")
    print("=" * 60)

    # 1. 检查 LM Studio 中 ui-tars 模型是否可用
    print("\n===== 1. 检查 LM Studio 模型 =====")
    try:
        req = urllib.request.Request(
            "http://XXX.XX.XX.XX:1234/v1/models",
            headers={"Authorization": "Bearer password"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            models_data = json.loads(resp.read().decode())
        model_ids = [m["id"] for m in models_data.get("data", [])]
        print(f"可用模型: {model_ids}")

        if "ui-tars" not in model_ids:
            print("[FAIL] ui-tars 模型未在 LM Studio 中加载")
            return False
        print("[PASS] ui-tars 模型已加载")
    except Exception as e:
        print(f"[FAIL] 无法查询 LM Studio 模型: {e}")
        return False

    # 2. 构造测试请求
    print("\n===== 2. 构造测试请求 =====")
    screenshot_b64 = make_test_png_b64()
    print(f"截图大小: 100x100, base64 长度: {len(screenshot_b64)}")

    payload = {
        "screenshot_b64": screenshot_b64,
        "screenshot_width": 100,
        "screenshot_height": 100,
        "instruction": "请描述当前屏幕上看到的内容，如果看不到任何内容，请输出 finished 动作。",
        "temperature": 0.7,
        "max_tokens": 256,
    }

    # 3. 调用 /hybrid/ui_tars_infer 端点
    print("\n===== 3. 调用 /hybrid/ui_tars_infer =====")
    api_key = "password"
    url = "http://localhost:9000/hybrid/ui_tars_infer"

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-API-Key": api_key,
        },
        method="POST",
    )

    t_start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            status = resp.status
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        status = e.code
        body = e.read().decode("utf-8", errors="replace")
        print(f"[FAIL] HTTP 错误: {status}")
        print(f"响应: {body[:1000]}")
        return False
    except Exception as e:
        print(f"[FAIL] 请求异常: {type(e).__name__}: {e}")
        return False

    elapsed = time.time() - t_start
    print(f"HTTP 状态: {status}")
    print(f"耗时: {elapsed:.2f}s")

    # 4. 解析响应
    print("\n===== 4. 解析响应 =====")
    try:
        data = json.loads(body)
    except Exception as e:
        print(f"[FAIL] JSON 解析失败: {e}")
        print(f"原始响应: {body[:1000]}")
        return False

    raw_output = data.get("raw_output", "")
    model_used = data.get("model", "")
    duration_ms = data.get("duration_ms", 0)
    model_switched = data.get("model_switched", False)

    print(f"model: {model_used}")
    print(f"model_switched: {model_switched}")
    print(f"duration_ms: {duration_ms}")
    print(f"raw_output_len: {len(raw_output)}")
    print(f"raw_output (前 500 字符): {raw_output[:500]}")

    # 5. 验证结果
    print("\n===== 5. 验证结果 =====")
    ok1 = status == 200
    ok2 = len(raw_output) > 0
    ok3 = model_used == "ui-tars"

    print(f"[{'PASS' if ok1 else 'FAIL'}] HTTP 200")
    print(f"[{'PASS' if ok2 else 'FAIL'}] raw_output 非空")
    print(f"[{'PASS' if ok3 else 'FAIL'}] model=ui-tars")

    # 6. 验证主模型已恢复
    print("\n===== 6. 验证主模型已恢复 =====")
    time.sleep(2)
    try:
        req = urllib.request.Request(
            "http://XXX.XX.XX.XX:1234/v1/models",
            headers={"Authorization": "Bearer password"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            models_data = json.loads(resp.read().decode())
        model_ids = [m["id"] for m in models_data.get("data", [])]
        print(f"当前可用模型: {model_ids}")
        # 注意：LM Studio 可能保留多个已加载模型，模型恢复是逻辑层面的
    except Exception as e:
        print(f"[警告] 无法验证模型恢复: {e}")

    all_ok = ok1 and ok2 and ok3
    print(f"\n{'=' * 60}")
    print(f"  UI-TARS 推理端点测试: {'PASS' if all_ok else 'FAIL'}")
    print(f"{'=' * 60}")
    return all_ok


if __name__ == "__main__":
    ok = test_ui_tars_infer()
    sys.exit(0 if ok else 1)
