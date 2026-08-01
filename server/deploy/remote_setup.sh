#!/bin/bash
# 服务器端部署脚本 - 在 XXX.XX.XX.XX 上执行
# 功能: 检查环境 + 创建数据库 + 准备目录

set -e

echo "===== 1. 检查 PostgreSQL ====="
systemctl is-active postgresql
psql --version

echo ""
echo "===== 2. 创建 petfox 数据库和用户 ====="
sudo -u postgres psql <<'SQL'
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'petuser') THEN
        CREATE USER petuser WITH PASSWORD 'password';
        RAISE NOTICE '创建用户 petuser';
    ELSE
        RAISE NOTICE '用户 petuser 已存在';
    END IF;
END
$$;

SELECT 'CREATE DATABASE petfox OWNER petuser'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'petfox')\gexec

GRANT ALL PRIVILEGES ON DATABASE petfox TO petuser;
SQL

echo ""
echo "===== 3. 数据库列表 ====="
sudo -u postgres psql -t -c "SELECT datname, pg_catalog.pg_get_userbyid(datdba) FROM pg_database;"

echo ""
echo "===== 4. 创建项目目录 ====="
mkdir -p /root/pet_ai_backend
mkdir -p /root/pet_ai_backend/logs
mkdir -p /root/pet_ai_backend/data
mkdir -p /root/pet_ai_backend/data/logs
mkdir -p /root/pet_ai_backend/data/memory_db
mkdir -p /root/pet_ai_backend/data/embedding_model
mkdir -p /root/models
mkdir -p /root/models/qwen3.6
mkdir -p /root/models/UI-TARS
mkdir -p /opt/searxng
ls -la /root/pet_ai_backend/

echo ""
echo "===== 5. 配置 PostgreSQL pg_hba.conf 允许密码连接 ====="
PG_HBA=$(find /var/lib/pgsql -name pg_hba.conf 2>/dev/null | head -1)
if [ -n "$PG_HBA" ]; then
    echo "pg_hba.conf: $PG_HBA"
    if ! grep -q "petfox" "$PG_HBA"; then
        cp "$PG_HBA" "${PG_HBA}.bak.$(date +%s)"
        echo "host    petfox    petuser    127.0.0.1/32    md5" >> "$PG_HBA"
        echo "host    petfox    petuser    ::1/128         md5" >> "$PG_HBA"
        systemctl reload postgresql
        echo "已添加 petuser 的密码认证规则"
    else
        echo "petuser 认证规则已存在"
    fi
fi

echo ""
echo "===== 6. 检查端口占用 ====="
ss -tlnp | grep -E ":(9000|8888|1234|5432) " || echo "所需端口均空闲"

echo ""
echo "===== 7. 测试数据库连接 ====="
PGPASSWORD=password psql -U petuser -h 127.0.0.1 -d petfox -c "SELECT current_user, current_database();" || echo "数据库连接失败"

echo ""
echo "===== 环境准备完成 ====="
