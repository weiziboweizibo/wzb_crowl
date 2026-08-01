#!/bin/bash
# SearXNG 部署脚本 v2 - 使用 pip 直接安装（不依赖 git clone）
set -e

SEARXNG_DIR=/opt/searxng

echo "===== 1. 检查 SearXNG 状态 ====="
if ss -tlnp | grep -q ":8888 "; then
    echo "SearXNG 已在 8888 端口运行"
    curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8888/
    echo ""
    exit 0
fi

echo ""
echo "===== 2. 安装 SearXNG（pip 方式） ====="
if [ ! -d "$SEARXNG_DIR/venv" ]; then
    python3 -m venv $SEARXNG_DIR/venv
fi
source $SEARXNG_DIR/venv/bin/activate
pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
# 使用 pip 直接安装 searxng
pip install searxng -i https://pypi.tuna.tsinghua.edu.cn/simple 2>&1 | tail -10 || {
    echo "pip 安装失败，尝试从 GitHub 镜像安装..."
    # 使用 ghproxy 镜像
    pip install "git+https://ghproxy.com/https://github.com/searxng/searxng.git" -i https://pypi.tuna.tsinghua.edu.cn/simple 2>&1 | tail -10
}

echo ""
echo "===== 3. 检查 searx 模块 ====="
python -c "import searx; print(searx.__file__)" 2>&1 || {
    echo "searx 模块未找到，尝试从源码安装..."
    # 下载 release tarball
    if [ ! -f /tmp/searxng.tar.gz ]; then
        wget -q --timeout=30 https://github.com/searxng/searxng/archive/refs/tags/v1.0.0.tar.gz -O /tmp/searxng.tar.gz || \
        wget -q --timeout=30 https://ghproxy.com/https://github.com/searxng/searxng/archive/refs/tags/v1.0.0.tar.gz -O /tmp/searxng.tar.gz
    fi
    if [ -f /tmp/searxng.tar.gz ]; then
        cd /tmp && tar xzf searxng.tar.gz
        cd searxng-1.0.0
        pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple 2>&1 | tail -5
    fi
}

python -c "import searx; print('searx path:', searx.__file__)"

echo ""
echo "===== 4. 创建配置文件 ====="
mkdir -p $SEARXNG_DIR
cat > $SEARXNG_DIR/searxng_settings.yml <<'EOF'
use_default_settings: true

general:
  debug: false
  instance_name: "Pet Fox Search"

search:
  safe_search: 0
  autocomplete: ""
  default_lang: "zh"
  formats:
    - html
    - json

server:
  secret_key: "petfox-searxng-2026-secret-change-me"
  bind_address: "127.0.0.1"
  port: 8888
  image_proxy: false
  http_protocol_version: "1.0"
  method: "POST"

ui:
  static_use_hash: true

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
    engine: bing
    shortcut: bi
    disabled: false
    allow_redirects: true

outgoing:
  request_timeout: 10
  max_request_timeout: 15
EOF

echo "配置已创建"

echo ""
echo "===== 5. 创建 systemd 服务 ====="
cat > /etc/systemd/system/searxng.service <<EOF
[Unit]
Description=SearXNG Search Engine
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$SEARXNG_DIR
Environment=SEARXNG_SETTINGS_PATH=$SEARXNG_DIR/searxng_settings.yml
ExecStart=$SEARXNG_DIR/venv/bin/python -m searx.webapp
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable searxng
systemctl restart searxng
sleep 8

echo ""
echo "===== 6. 检查状态 ====="
systemctl status searxng --no-pager | head -15
echo "---"
ss -tlnp | grep ":8888 " || echo "8888 端口未监听"
echo "---"
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://127.0.0.1:8888/ || echo "请求失败"
echo "---"
echo "日志（最后 30 行）:"
journalctl -u searxng -n 30 --no-pager 2>/dev/null | tail -30
