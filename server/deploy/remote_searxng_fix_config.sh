#!/bin/bash
# 修复 SearXNG 配置文件 - 添加 secret_key
set -e

LOG_PREFIX="[SearXNG-FixConfig]"
echo "$LOG_PREFIX 生成 secret_key ..."
SECRET_KEY=$(/opt/searxng/venv/bin/python -c "import secrets; print(secrets.token_hex(32))")
echo "$LOG_PREFIX secret_key: ${SECRET_KEY:0:16}..."

echo "$LOG_PREFIX 写入配置文件 ..."
cat > /opt/searxng/searxng_settings.yml <<EOF
use_default_settings: true

server:
    secret_key: "${SECRET_KEY}"
    bind_address: "127.0.0.1"
    port: 8888
    image_proxy: true
    limiter: false
    public_instance: false

general:
    instance_name: "PetFox SearXNG"
    debug: false

search:
    safe_search: 0
    autocomplete: ""
    default_lang: "zh-CN"
    formats:
        - html
        - json

engines:
    - name: sogou
      disabled: true
    - name: 360search
      disabled: true
    - name: ahmia
      disabled: true
    - name: torch
      disabled: true
    - name: bing
      disabled: false
      allow_redirects: true

outgoing:
    request_timeout: 10
    max_request_timeout: 15
EOF

echo "$LOG_PREFIX 重启服务 ..."
systemctl restart searxng.service

echo "$LOG_PREFIX 等待 8888 端口 ..."
for i in {1..30}; do
    if ss -tlnp 2>/dev/null | grep -E '127\.0\.0\.1:8888|0\.0\.0\.0:8888' | grep -v ':18888'; then
        echo "$LOG_PREFIX ✓ 8888 已监听"
        break
    fi
    sleep 1
    if [[ $i -eq 30 ]]; then
        echo "$LOG_PREFIX 30 秒后仍未监听"
        systemctl status searxng.service --no-pager -l | tail -20
        echo "$LOG_PREFIX 错误日志："
        tail -30 /opt/searxng/logs/searxng_error.log 2>/dev/null || true
        exit 1
    fi
done

echo "$LOG_PREFIX 健康检查 ..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:8888/" || echo "000")
echo "$LOG_PREFIX 首页 HTTP: $HTTP_CODE"

JSON_TEST=$(curl -s "http://127.0.0.1:8888/search?q=test&format=json" -o /tmp/searx_test.json -w "%{http_code}")
echo "$LOG_PREFIX JSON API HTTP: $JSON_TEST"
if [[ -f /tmp/searx_test.json ]]; then
    echo "$LOG_PREFIX JSON 结果前 200 字符："
    head -c 200 /tmp/searx_test.json
    echo ""
fi

echo "$LOG_PREFIX 完成"
systemctl status searxng.service --no-pager | head -10
