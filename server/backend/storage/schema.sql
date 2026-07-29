-- 桌面宠物 AI 服务器端数据库 schema
-- 适用于 PostgreSQL

-- 设备表
CREATE TABLE IF NOT EXISTS devices (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    status VARCHAR(50) DEFAULT 'active',
    created_at BIGINT NOT NULL,
    last_seen BIGINT,
    metadata JSONB
);

-- 对话历史表
CREATE TABLE IF NOT EXISTS chat_history (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    thinking TEXT,
    tool_calls JSONB,
    timeline JSONB,  -- 按时间顺序的完整事件流（thinking/tool/reply 交错），解决分类存储丢失顺序的问题
    images JSONB,
    tokens_used INTEGER,
    created_at BIGINT NOT NULL,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_chat_history_device ON chat_history(device_id);
CREATE INDEX IF NOT EXISTS idx_chat_history_created ON chat_history(created_at DESC);

-- 用户设置表
CREATE TABLE IF NOT EXISTS user_settings (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(255) NOT NULL,
    key VARCHAR(255) NOT NULL,
    value JSONB,
    updated_at BIGINT NOT NULL,
    UNIQUE(device_id, key),
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE
);

-- Token 使用统计表
CREATE TABLE IF NOT EXISTS token_usage (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(255) NOT NULL,
    prompt_tokens INTEGER NOT NULL,
    completion_tokens INTEGER NOT NULL,
    total_tokens INTEGER NOT NULL,
    model VARCHAR(255),
    created_at BIGINT NOT NULL,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_token_usage_device ON token_usage(device_id);
CREATE INDEX IF NOT EXISTS idx_token_usage_created ON token_usage(created_at DESC);

-- 审计日志表
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(255),
    action VARCHAR(255) NOT NULL,
    resource VARCHAR(255),
    details JSONB,
    ip_address VARCHAR(45),
    created_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_logs_device ON audit_logs(device_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);

-- 记忆元数据表
CREATE TABLE IF NOT EXISTS memory_metadata (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(255) NOT NULL,
    memory_id VARCHAR(255) UNIQUE NOT NULL,
    memory_type VARCHAR(50),
    importance FLOAT DEFAULT 0.5,
    created_at BIGINT NOT NULL,
    updated_at BIGINT,
    metadata JSONB,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_memory_metadata_device ON memory_metadata(device_id);
CREATE INDEX IF NOT EXISTS idx_memory_metadata_type ON memory_metadata(memory_type);

-- 任务编排表（定时任务/待办任务）
CREATE TABLE IF NOT EXISTS scheduled_tasks (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(64) UNIQUE NOT NULL,          -- UUID，任务唯一标识
    device_id VARCHAR(255) NOT NULL,              -- 所属设备
    title VARCHAR(255),                           -- 任务标题
    content TEXT NOT NULL,                        -- 任务内容（到时间后发给模型的指令）
    scheduled_at BIGINT NOT NULL,                 -- 计划执行时间（epoch 毫秒）
    status VARCHAR(50) DEFAULT 'pending',         -- pending/running/succeeded/failed/cancelled
    result TEXT,                                  -- 任务执行结果
    error TEXT,                                   -- 失败原因
    created_at BIGINT NOT NULL,                   -- 创建时间
    started_at BIGINT,                            -- 开始执行时间
    finished_at BIGINT,                           -- 执行完成时间
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_scheduled_tasks_device ON scheduled_tasks(device_id);
CREATE INDEX IF NOT EXISTS idx_scheduled_tasks_status ON scheduled_tasks(status);
CREATE INDEX IF NOT EXISTS idx_scheduled_tasks_scheduled ON scheduled_tasks(scheduled_at);
