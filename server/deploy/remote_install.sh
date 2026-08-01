#!/bin/bash
# 服务器端安装脚本 - 在 XXX.XX.XX.XX 上执行
# 功能: 创建 venv + 安装依赖 + 初始化数据库 + 配置环境

set -e

cd /root/pet_ai_backend

echo "===== 1. 创建 Python 虚拟环境 ====="
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "venv 已创建"
else
    echo "venv 已存在"
fi

source venv/bin/activate

echo ""
echo "===== 2. 升级 pip ====="
pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple

echo ""
echo "===== 3. 安装核心依赖（先装最小集，让后端能启动） ====="
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple \
    fastapi \
    "uvicorn[standard]" \
    httpx \
    "pydantic>=2.6.1" \
    psycopg2-binary \
    "psutil>=5.9.0" \
    "websockets>=12.0" \
    Python-dotenv

echo ""
echo "===== 4. 安装其他依赖（可选，失败不阻塞） ====="
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple \
    "nvidia-ml-py>=11.5.0" \
    || echo "nvidia-ml-py 安装失败（非致命）"

# 可选依赖（如果安装失败，不影响后端启动）
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple chromadb sentence-transformers 2>&1 | tail -5 || echo "chromadb 安装失败（非致命，记忆系统将禁用）"
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple faster-whisper 2>&1 | tail -5 || echo "faster-whisper 安装失败（非致命，STT 将禁用）"
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple ChatTTS 2>&1 | tail -5 || echo "ChatTTS 安装失败（非致命，TTS 将禁用）"

echo ""
echo "===== 5. 初始化 PostgreSQL 表结构 ====="
if [ -f "storage/schema.sql" ]; then
    PGPASSWORD=password psql -U petuser -h 127.0.0.1 -d petfox -f storage/schema.sql
    echo "表结构初始化完成"
else
    echo "警告: storage/schema.sql 不存在"
    # 查找其他可能的 schema.sql 位置
    find /root/pet_ai_backend -name "schema.sql" 2>/dev/null
fi

echo ""
echo "===== 6. 验证表结构 ====="
PGPASSWORD=password psql -U petuser -h 127.0.0.1 -d petfox -c "\\dt"

echo ""
echo "===== 7. 生成 MCP_WS_SECRET ====="
MCP_SECRET=$(openssl rand -hex 32)
echo "生成的密钥: $MCP_SECRET"

echo ""
echo "===== 8. 创建 .env 文件 ====="
cat > /root/pet_ai_backend/.env <<EOF
# 数据库
DATABASE_URL=postgresql://petuser:password@127.0.0.1:5432/petfox

# SearXNG
SEARXNG_URL=http://127.0.0.1:8888

# MCP WebSocket 签名密钥
MCP_WS_SECRET=$MCP_SECRET

# 日志
LOG_LEVEL=INFO

# 服务器配置
HOST=0.0.0.0
BACKEND_PORT=9000
LMSTUDIO_PORT=1234

# API Key（与客户端保持一致）
API_KEY=password
EOF
echo ".env 已创建"
cat /root/pet_ai_backend/.env

echo ""
echo "===== 9. 保存 MCP_WS_SECRET 到文件（供客户端同步使用） ====="
echo "$MCP_SECRET" > /root/pet_ai_backend/mcp_secret.txt
chmod 600 /root/pet_ai_backend/mcp_secret.txt

echo ""
echo "===== 10. 创建日志目录 ====="
mkdir -p /root/pet_ai_backend/logs
mkdir -p /root/pet_ai_backend/data/logs
mkdir -p /root/pet_ai_backend/data/memory_db

echo ""
echo "===== 安装完成 ====="
echo ""
echo "下一步:"
echo "1. 部署 SearXNG（可选，不部署则网络搜索不可用）"
echo "2. 启动后端: cd /root/pet_ai_backend && source venv/bin/activate && python main.py"
echo "3. 客户端需要更新 MCP_WS_SECRET 与服务器一致"
