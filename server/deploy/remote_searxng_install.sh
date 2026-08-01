#!/bin/bash
# SearXNG 服务器安装脚本（基于本地源码包安装）
# 输入：/opt/searxng-master.zip
# 输出：/opt/searxng/ 运行环境 + searxng systemd 服务（端口 8888）
set -euo pipefail

LOG_PREFIX="[SearXNG-Install]"
echo "$LOG_PREFIX 开始安装 SearXNG"

# ----------------------------------------
# 1. 前置检查
# ----------------------------------------
TAR_FILE="/opt/searxng-master.tar.gz"
SRC_DIR="/opt/searxng-src"
INSTALL_DIR="/opt/searxng"
VENV_DIR="$INSTALL_DIR/venv"

if [[ ! -f "$TAR_FILE" ]]; then
    echo "$LOG_PREFIX 错误：$TAR_FILE 不存在"
    exit 1
fi

# 清理旧的安装目录
if [[ -d "$SRC_DIR" ]]; then
    echo "$LOG_PREFIX 清理旧的源码目录 $SRC_DIR"
    rm -rf "$SRC_DIR"
fi

# ----------------------------------------
# 2. 解压源码
# ----------------------------------------
echo "$LOG_PREFIX 解压 $TAR_FILE 到 $SRC_DIR ..."
mkdir -p "$SRC_DIR"
if ! tar -xzf "$TAR_FILE" -C "$SRC_DIR"; then
    echo "$LOG_PREFIX 错误：解压失败"
    exit 1
fi

# 检查解压结果：SearXNG 仓库根目录应包含 setup.py 或 pyproject.toml
SEARX_ROOT=""
for sub in "$SRC_DIR" "$SRC_DIR/searxng-master" "$SRC_DIR/searxng" "$SRC_DIR/searxng-searxng"; do
    if [[ -f "$sub/setup.py" || -f "$sub/pyproject.toml" ]]; then
        SEARX_ROOT="$sub"
        break
    fi
done
if [[ -z "$SEARX_ROOT" ]]; then
    echo "$LOG_PREFIX 错误：解压后未找到 setup.py / pyproject.toml"
    echo "$LOG_PREFIX 目录结构："
    find "$SRC_DIR" -maxdepth 3 -type f \( -name "setup.py" -o -name "pyproject.toml" \) 2>/dev/null
    ls -la "$SRC_DIR"
    exit 1
fi
echo "$LOG_PREFIX SearXNG 源码根目录: $SEARX_ROOT"

# ----------------------------------------
# 3. 准备 venv
# ----------------------------------------
if [[ ! -d "$VENV_DIR" ]]; then
    echo "$LOG_PREFIX 创建 venv $VENV_DIR ..."
    python3 -m venv "$VENV_DIR"
fi
echo "$LOG_PREFIX 升级 pip ..."
"$VENV_DIR/bin/pip" install --upgrade pip setuptools wheel -i https://pypi.tuna.tsinghua.edu.cn/simple

# ----------------------------------------
# 4. 安装 SearXNG 依赖（requirements.txt）+ editable 安装
#    注意：setup.py 顶部 `from searx import get_setting` 会触发 searx/__init__.py 的
#    `import msgspec`，所以必须先装 requirements.txt（含 msgspec），然后用
#    --no-build-isolation 让 setup.py 复用 venv 里已安装的 msgspec。
# ----------------------------------------
echo "$LOG_PREFIX 安装 requirements.txt ..."
cd "$SEARX_ROOT"
"$VENV_DIR/bin/pip" install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

echo "$LOG_PREFIX 以 editable 模式安装 searxng（无 build 隔离）..."
"$VENV_DIR/bin/pip" install -e . --no-build-isolation -i https://pypi.tuna.tsinghua.edu.cn/simple

# 验证 import
echo "$LOG_PREFIX 验证 searx 模块 ..."
if ! "$VENV_DIR/bin/python" -c "import searx; print('searx version:', getattr(searx, '__version__', 'unknown'))" 2>&1; then
    echo "$LOG_PREFIX 错误：searx 模块导入失败"
    exit 1
fi

# ----------------------------------------
# 5. 创建配置文件 searxng_settings.yml
# ----------------------------------------
SETTINGS_FILE="$INSTALL_DIR/searxng_settings.yml"
echo "$LOG_PREFIX 创建配置文件 $SETTINGS_FILE"
SECRET_KEY=$("$VENV_DIR/bin/python" -c "import secrets; print(secrets.token_hex(32))")
cat > "$SETTINGS_FILE" <<EOF
use_default_settings: true

server:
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

# 禁用容易触发验证码/加载失败的引擎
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

# 启用 JSON 格式输出（API 调用必需）
outgoing:
    request_timeout: 10
    max_request_timeout: 15
EOF

# ----------------------------------------
# 6. 创建 systemd 服务
# ----------------------------------------
SERVICE_FILE="/etc/systemd/system/searxng.service"
echo "$LOG_PREFIX 创建 systemd 服务 $SERVICE_FILE"
cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=SearXNG Search Engine for PetFox
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment=SEARXNG_SETTINGS_PATH=$SETTINGS_FILE
Environment=VIRTUAL_ENV=$VENV_DIR
ExecStart=$VENV_DIR/bin/python -m searx.webapp
Restart=on-failure
RestartSec=5
StandardOutput=append:$INSTALL_DIR/logs/searxng.log
StandardError=append:$INSTALL_DIR/logs/searxng_error.log

[Install]
WantedBy=multi-user.target
EOF

mkdir -p "$INSTALL_DIR/logs"

# ----------------------------------------
# 7. 启动服务 + 验证
# ----------------------------------------
systemctl daemon-reload
systemctl enable searxng.service
systemctl restart searxng.service

echo "$LOG_PREFIX 等待 8888 端口启动 ..."
for i in {1..30}; do
    if ss -tlnp | grep -q ":8888"; then
        echo "$LOG_PREFIX ✓ SearXNG 已监听 8888"
        break
    fi
    sleep 1
    if [[ $i -eq 30 ]]; then
        echo "$LOG_PREFIX 警告：30 秒内 8888 端口仍未启动"
        echo "$LOG_PREFIX 服务状态："
        systemctl status searxng.service --no-pager -l | tail -30
        echo "$LOG_PREFIX 错误日志（最后 30 行）："
        tail -30 "$INSTALL_DIR/logs/searxng_error.log" 2>/dev/null || true
        exit 1
    fi
done

# ----------------------------------------
# 8. 健康检查
# ----------------------------------------
echo "$LOG_PREFIX 健康检查 ..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:8888/" || echo "000")
if [[ "$HTTP_CODE" == "200" ]]; then
    echo "$LOG_PREFIX ✓ SearXNG 首页可访问（HTTP 200）"
else
    echo "$LOG_PREFIX 警告：首页 HTTP $HTTP_CODE（仍在启动中？）"
fi

# 测试 JSON API
JSON_TEST=$(curl -s "http://127.0.0.1:8888/search?q=test&format=json" | head -c 200 || echo "")
if [[ -n "$JSON_TEST" ]]; then
    echo "$LOG_PREFIX ✓ JSON API 可用"
else
    echo "$LOG_PREFIX 警告：JSON API 暂无响应"
fi

echo "$LOG_PREFIX 安装完成"
echo "$LOG_PREFIX - venv: $VENV_DIR"
echo "$LOG_PREFIX - 源码: $SEARX_ROOT"
echo "$LOG_PREFIX - 配置: $SETTINGS_FILE"
echo "$LOG_PREFIX - 服务: searxng.service"
echo "$LOG_PREFIX - 端口: 8888"
echo "$LOG_PREFIX - 日志: $INSTALL_DIR/logs/"
systemctl status searxng.service --no-pager -l | head -10
