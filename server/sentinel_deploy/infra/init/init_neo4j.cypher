// SENTINEL-OSINT Neo4j 初始化脚本
// 创建约束（唯一性）
CREATE CONSTRAINT person_email_unique IF NOT EXISTS FOR (p:Person) REQUIRE p.email IS UNIQUE;
CREATE CONSTRAINT person_id_unique IF NOT EXISTS FOR (p:Person) REQUIRE p.person_id IS UNIQUE;
CREATE CONSTRAINT email_addr_unique IF NOT EXISTS FOR (e:Email) REQUIRE e.address IS UNIQUE;
CREATE CONSTRAINT username_val_unique IF NOT EXISTS FOR (u:Username) REQUIRE u.value IS UNIQUE;
CREATE CONSTRAINT domain_name_unique IF NOT EXISTS FOR (d:Domain) REQUIRE d.name IS UNIQUE;
CREATE CONSTRAINT leak_source_unique IF NOT EXISTS FOR (l:Leak) REQUIRE l.source IS UNIQUE;

// 创建索引
CREATE INDEX person_name_idx IF NOT EXISTS FOR (p:Person) ON (p.name);
CREATE INDEX person_confidence_idx IF NOT EXISTS FOR (p:Person) ON (p.confidence);

// 创建全文索引（用于模糊搜索）
CREATE FULLTEXT INDEX person_fulltext IF NOT EXISTS FOR (p:Person) ON EACH [p.name, p.aliases];
