-- 桌面宠物 AI 服务器端数据库初始化脚本
-- 由 deploy.py 调用执行
--
-- 创建内容：
-- 1. 数据库 petfox
-- 2. 用户 petuser（密码 password）
-- 3. 授权 petuser 对 petfox 的所有权限
--
-- 表结构由 backend/storage/schema.sql 创建（deploy.py 会单独执行）
--
-- 注意：此脚本需要以 PostgreSQL 超级用户（如 postgres）身份执行：
--   psql -U postgres -f init_db.sql

-- ============================================
-- 创建数据库 petfox
-- ============================================
-- PostgreSQL 不支持 IF NOT EXISTS 直接创建数据库，需要用 DO 块
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'petfox') THEN
        CREATE DATABASE petfox;
        RAISE NOTICE '数据库 petfox 已创建';
    ELSE
        RAISE NOTICE '数据库 petfox 已存在，跳过创建';
    END IF;
END $$;

-- ============================================
-- 创建用户 petuser
-- ============================================
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'petuser') THEN
        CREATE USER petuser WITH PASSWORD 'password';
        RAISE NOTICE '用户 petuser 已创建';
    ELSE
        RAISE NOTICE '用户 petuser 已存在，跳过创建';
    END IF;
END $$;

-- ============================================
-- 授权
-- ============================================
GRANT ALL PRIVILEGES ON DATABASE petfox TO petuser;

-- 切换到 petfox 数据库后授权 schema（此处的 GRANT 仅对当前连接的数据库生效）
-- 完整的表权限在 schema.sql 执行后由以下命令授予：
--   GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO petuser;
--   GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO petuser;
-- schema.sql 中使用 CREATE TABLE IF NOT EXISTS，重复执行安全
