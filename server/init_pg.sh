#!/bin/bash
# 初始化 PostgreSQL osint 数据库和 schema
set -e

# 创建用户和数据库
sudo -u postgres psql -c "CREATE USER osint WITH PASSWORD 'password';" 2>/dev/null || echo "USER osint already exists"
sudo -u postgres psql -c "CREATE DATABASE osint OWNER osint;" 2>/dev/null || echo "DB osint already exists"
sudo -u postgres psql -d osint -c "GRANT ALL PRIVILEGES ON DATABASE osint TO osint;"

# 安装 pgvector 扩展（如果没有）
sudo -u postgres psql -d osint -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>/dev/null || {
    echo "pgvector extension not available, installing..."
    dnf install -y postgresql13-devel 2>/dev/null || true
    # 尝试安装 pgvector
    cd /tmp && git clone --depth 1 https://github.com/pgvector/pgvector.git 2>/dev/null || true
    cd /tmp/pgvector && make && make install 2>/dev/null || echo "pgvector build failed (non-fatal)"
    sudo -u postgres psql -d osint -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>/dev/null || echo "vector extension failed (non-fatal)"
}

# uuid-ossp 扩展
sudo -u postgres psql -d osint -c 'CREATE EXTENSION IF NOT EXISTS "uuid-ossp";' 2>/dev/null || echo "uuid-ossp failed"

# 应用 schema
sudo -u postgres psql -d osint << 'SCHEMA_EOF'
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS cases (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    owner VARCHAR(255) NOT NULL,
    auth_type VARCHAR(50) CHECK (auth_type IN ('self','due_diligence','journalist')),
    doc_uuid UUID,
    jurisdiction VARCHAR(10) DEFAULT 'CN',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_cases_owner_expires ON cases(owner, expires_at);

CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGSERIAL PRIMARY KEY,
    case_id UUID REFERENCES cases(id),
    actor VARCHAR(255),
    target_type VARCHAR(50),
    target_val TEXT,
    tools_used JSONB,
    sources_hit JSONB,
    confidence REAL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_case_created ON audit_logs(case_id, created_at);

CREATE TABLE IF NOT EXISTS investigations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID REFERENCES cases(id),
    query_json JSONB,
    persona_cluster_json JSONB,
    neo4j_graph_id VARCHAR(100),
    report_md TEXT,
    status VARCHAR(20) DEFAULT 'running',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    finished_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_inv_case ON investigations(case_id);
CREATE INDEX IF NOT EXISTS idx_inv_status ON investigations(status);

-- WORM 审计规则（禁止 UPDATE/DELETE）
DROP RULE IF EXISTS audit_no_update ON audit_logs;
CREATE RULE audit_no_update AS ON UPDATE TO audit_logs DO INSTEAD NOTHING;
DROP RULE IF EXISTS audit_no_delete ON audit_logs;
CREATE RULE audit_no_delete AS ON DELETE TO audit_logs DO INSTEAD NOTHING;

-- purge 函数
CREATE OR REPLACE FUNCTION purge_expired_cases() RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM cases WHERE expires_at < NOW() - INTERVAL '90 days';
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

SCHEMA_EOF

echo "PostgreSQL osint database schema created successfully"
sudo -u postgres psql -d osint -c "\dt" 2>/dev/null
