#!/bin/bash
# SearXNG 部署脚本 - 在 XXX.XX.XX.XX 上执行
# 功能: 部署 SearXNG 搜索引擎到端口 8888

set -e

SEARXNG_DIR=/opt/searxng
SEARXNG_SRC=/opt/searxng-src

echo "===== 1. 检查 SearXNG 是否已部署 ====="
if [ -d "$SEARXNG_DIR/searx" ] && [ -f "$SEARXNG_DIR/searx/webapp.py" ]; then
    echo "SearXNG 已部署在 $SEARXNG_DIR"
    if ss -tlnp | grep -q ":8888 "; then
        echo "SearXNG 已在运行"
        exit 0
    fi
else
    echo "SearXNG 未部署，开始部署..."
fi

echo ""
echo "===== 2. 安装系统依赖 ====="
yum install -y python3 python3-devel python3-pip git libxml2-devel libxslt-devel libffi-devel openssl-devel

echo ""
echo "===== 3. 克隆 SearXNG 源码 ====="
if [ ! -d "$SEARXNG_SRC" ]; then
    git clone --depth 1 https://github.com/searxng/searxng.git $SEARXNG_SRC
fi
cd $SEARXNG_SRC

echo ""
echo "===== 4. 创建 SearXNG venv ====="
python3 -m venv $SEARXNG_DIR/venv
source $SEARXNG_DIR/venv/bin/activate
pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple

echo ""
echo "===== 5. 安装 SearXNG ====="
pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple 2>&1 | tail -10

echo ""
echo "===== 6. 复制源码到部署目录 ====="
mkdir -p $SEARXNG_DIR
cp -r searx $SEARXNG_DIR/
cp -r searxng $SEARXNG_DIR/ 2>/dev/null || true
cp manage $SEARXNG_DIR/ 2>/dev/null || true
cp setup.py $SEARXNG_DIR/ 2>/dev/null || true

echo ""
echo "===== 7. 创建配置文件 ====="
cat > $SEARXNG_DIR/searxng_settings.yml <<'EOF'
use_default_settings: true

general:
  debug: false
  instance_name: "Pet Fox Search"
  privacypolicy_url: false
  contact_url: false

search:
  safe_search: 0
  autocomplete: ""
  default_lang: "zh"
  formats:
    - html
    - json

server:
  secret_key: "petfox-searxng-secret-2026-change-in-production"
  bind_address: "127.0.0.1"
  port: 8888
  image_proxy: false
  http_protocol_version: "1.0"
  method: "POST"

ui:
  static_use_hash: true

# 禁用部分搜索引擎（避免验证码和加载失败）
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
  useragent_suffix: ""
  pool_maxsize: 10
EOF

echo "配置文件已创建: $SEARXNG_DIR/searxng_settings.yml"

echo ""
echo "===== 8. 创建 systemd 服务 ====="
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
systemctl start searxng
sleep 5
systemctl status searxng --no-pager | head -15

echo ""
echo "===== 9. 验证 SearXNG ====="
for i in 1 2 3 4 5 6 7 8 9 10; do
    if curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8888/ | grep -q "200\|302\|301"; then
        echo "SearXNG 已就绪"
        curl -s "http://127.0.0.1:8888/search?q=test&format=json" | head -100
        exit 0
    fi
    echo "等待 SearXNG 就绪 ($i/10)..."
    sleep 3
done

echo "警告: SearXNG 未在预期时间内就绪"
systemctl status searxng --no-pager
journalctl -u searxng -n 30 --no-pager
