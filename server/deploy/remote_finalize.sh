#!/bin/bash
# 服务器端最终化部署 - 创建 systemd 服务 + 防火墙配置
set -e

echo "===== 1. 停止当前后端进程 ====="
pkill -f "python main.py" 2>/dev/null || true
sleep 2
ps aux | grep "python main.py" | grep -v grep || echo "后端进程已停止"

echo ""
echo "===== 2. 创建 systemd 服务 ====="
cat > /etc/systemd/system/petfox-backend.service <<'EOF'
[Unit]
Description=Pet Fox AI Backend Server
After=network.target postgresql.service

[Service]
Type=simple
User=root
WorkingDirectory=/root/pet_ai_backend
Environment=PYTHONPATH=/root/pet_ai_backend
ExecStart=/root/pet_ai_backend/venv/bin/python main.py
Restart=on-failure
RestartSec=10
StandardOutput=append:/root/pet_ai_backend/logs/systemd.log
StandardError=append:/root/pet_ai_backend/logs/systemd_error.log

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable petfox-backend
systemctl start petfox-backend
sleep 15

echo ""
echo "===== 3. 检查服务状态 ====="
systemctl status petfox-backend --no-pager | head -20

echo ""
echo "===== 4. 验证端口和健康检查 ====="
ss -tlnp | grep -E ":(9000|8003) "
echo "---"
curl -s http://127.0.0.1:9000/health
echo ""
echo "---"
curl -s -H "X-API-Key: password" http://127.0.0.1:9000/admin/status | head -100

echo ""
echo "===== 5. 配置防火墙开放端口 ====="
firewall-cmd --permanent --add-port=9000/tcp 2>/dev/null || true
firewall-cmd --permanent --add-port=8003/tcp 2>/dev/null || true
firewall-cmd --reload 2>/dev/null || true
firewall-cmd --list-ports 2>/dev/null || echo "防火墙未配置"

echo ""
echo "===== 6. 显示 MCP_WS_SECRET（供客户端配置） ====="
cat /root/pet_ai_backend/.env | grep MCP_WS_SECRET

echo ""
echo "===== 部署完成 ====="
echo ""
echo "服务器端 API 端点:"
echo "  - GET  http://XXX.XX.XX.XX:9000/health"
echo "  - GET  http://XXX.XX.XX.XX:9000/admin/status (需要 X-API-Key)"
echo "  - POST http://XXX.XX.XX.XX:9000/v1/chat/completions (需要 X-API-Key)"
echo "  - WS   ws://XXX.XX.XX.XX:9000/ws/mcp (需要 api_key 参数)"
echo ""
echo "客户端需更新 MCP_WS_SECRET 与服务器一致"
