#!/bin/bash
# SENTINEL-OSINT 一键启动脚本
set -e

DEPLOY_ROOT="${DEPLOY_ROOT:-/opt/sentinel/sentinel_deploy}"

# 创建数据目录
mkdir -p /opt/{neo4j,milvus,postgresql,osint_hot,llm_models}
mkdir -p /data/{leaks/{raw,processed},crawl,media,minio}

# 创建共享网络（所有 compose 文件均以 external 引用 sentinel_net）
docker network create sentinel_net 2>/dev/null || true

# 启动基础设施
cd "$DEPLOY_ROOT/infra"
docker compose -f docker-compose.infra.yml up -d

# 等待 PG 就绪
until docker compose exec postgres pg_isready; do sleep 2; done

# 初始化 PG
docker compose exec -T postgres psql -U postgres -d osint < init/init_pg.sql

# 等待 Neo4j 就绪
until curl -s http://localhost:7474 | grep -q neo4j; do sleep 2; done

# 初始化 Neo4j
cat init/init_neo4j.cypher | docker compose exec -T neo4j cypher-shell -u neo4j -p password

# 启动 OSINT 工具层
cd "$DEPLOY_ROOT/osint"
docker compose -f docker-compose.osint.yml up -d

# 启动多模态层
cd "$DEPLOY_ROOT/mm"
docker compose -f docker-compose.mm.yml up -d

# 启动 Agent 层
cd "$DEPLOY_ROOT/agent"
docker compose -f docker-compose.agent.yml up -d

# 启动前端
cd "$DEPLOY_ROOT/frontend"
docker compose -f docker-compose.frontend.yml up -d

echo "SENTINEL-OSINT 全栈启动完成"
