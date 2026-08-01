"""创建 OpenClaw 配置文件"""
import json
import os

config_dir = "/root/openclaw/.openclaw/state"
os.makedirs(config_dir, exist_ok=True)

cfg = {
    "models": {
        "providers": {
            "lmstudio": {
                "baseUrl": "http://127.0.0.1:1234/v1",
                "apiKey": "lm-studio",
                "api": "openai-completions",
                "timeoutSeconds": 600,
                "agentRuntime": {"id": "openclaw"},
                "models": [{
                    "id": "qwen3-6b-instruct-2507-gguf",
                    "name": "Qwen3 6B Instruct",
                    "contextWindow": 262144,
                    "maxTokens": 8192
                }]
            }
        }
    },
    "agents": {
        "defaults": {
            "model": {"primary": "lmstudio/qwen3-6b-instruct-2507-gguf"},
            "compaction": {"mode": "safeguard"},
            "thinkingDefault": "off",
            "timeoutSeconds": 1200
        }
    },
    "plugins": {
        "bundledDiscovery": "compat",
        "entries": {"codex": {"enabled": False}}
    },
    "gateway": {
        "auth": {
            "mode": "token",
            "token": "password"
        },
        "remote": {
            "url": "ws://127.0.0.1:18789",
            "token": "password"
        }
    },
    "diagnostics": {
        "enabled": True,
        "stuckSessionWarnMs": 60000,
        "stuckSessionAbortMs": 900000
    }
}

config_path = os.path.join(config_dir, "openclaw.json")
with open(config_path, "w") as f:
    json.dump(cfg, f, indent=2, ensure_ascii=False)

print(f"Config written to {config_path}")
print(f"File size: {os.path.getsize(config_path)} bytes")
