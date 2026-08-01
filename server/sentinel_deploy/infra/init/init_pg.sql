-- SENTINEL-OSINT PostgreSQL 初始化脚本
CREATE EXTENSION IF NOT EXISTS pgvector;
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

-- 审计日志 WORM（追加专用，禁止 UPDATE/DELETE）
CREATE RULE audit_no_update AS ON UPDATE TO audit_logs DO INSTEAD NOTHING;
CREATE RULE audit_no_delete AS ON DELETE TO audit_logs DO INSTEAD NOTHING;

-- 自动清理 90 天以上审计日志的函数（仅清理过期 case）
CREATE OR REPLACE FUNCTION purge_expired_cases() RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM cases WHERE expires_at < NOW() - INTERVAL '90 days';
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;
