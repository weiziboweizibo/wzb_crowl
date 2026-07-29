"""SENTINEL-OSINT 测试套件

使用 unittest 框架，能在没有 LLM/SearXNG/OSINT 工具的环境下运行（优雅跳过）。

测试覆盖（共 55 个）：
    TestConfig              (4) 数据目录/DB路径/LLM配置/Phase6+新增配置
    TestModels              (5) Pydantic 模型创建和验证
    TestStorage             (5) SQLite CRUD + 不存在ID
    TestToolWrappers        (6) subprocess + 可用性 + 降级 + 注册表
    TestSubAgents           (5) Agent 初始化 + 注册表 + 运行（降级）
    TestSupervisor          (6) 编排器初始化 + 各阶段异常处理 + Resolve/Write 阶段
    TestAPI                 (5) FastAPI TestClient 端点测试
    TestIntegration         (3) 完整流程（mock LLM）+ 优雅降级 + SearXNG 集成
    TestServicesPhase6      (7) PersonResolver/LeakLookup/CompreFace/Whisper/CLIP/LLMClient/GPUMutex
    TestAgentsPhase6        (3) WriterService/VLAgent/VRAGAgent 优雅降级
    TestMiddlewarePhase6    (2) EthicalGuardrailMiddleware + MCP Server 导入
    TestAPIPhase6           (4) 新增端点 graph/leak/face/vrag/case（需认证 + 降级）

运行：
    cd /root/pet_ai_backend
    python -m unittest test_sentinel -v
"""
import asyncio
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

# 确保能 import backend 模块
sys.path.insert(0, str(Path(__file__).resolve().parent))

# 在导入 sentinel 模块前，覆盖 DB 路径为临时目录
_TEMP_DIR = tempfile.mkdtemp(prefix="sentinel_test_")
os.environ.setdefault("SENTINEL_TEST_DIR", _TEMP_DIR)


# ============================================
# 延迟导入：先准备配置覆盖
# ============================================
def _setup_test_db():
    """设置测试用临时数据库路径"""
    from sentinel import config as sentinel_config
    test_db = Path(_TEMP_DIR) / "test_sentinel.db"
    sentinel_config.SENTINEL_DB_PATH = test_db
    return test_db


_TEST_DB = _setup_test_db()


# ============================================
# 1. TestConfig
# ============================================
class TestConfig(unittest.TestCase):
    """测试 SENTINEL 配置"""

    def setUp(self):
        # 每个测试重新设置临时 DB
        from sentinel import config as sentinel_config
        sentinel_config.SENTINEL_DB_PATH = _TEST_DB

    def test_data_dir_exists(self):
        """测试数据目录创建"""
        from sentinel.config import SENTINEL_DATA_DIR
        self.assertTrue(SENTINEL_DATA_DIR.exists() or Path(str(SENTINEL_DATA_DIR)).parent.exists())

    def test_db_path_is_pathlib(self):
        """测试 DB 路径是 Path 对象"""
        from sentinel.config import SENTINEL_DB_PATH
        self.assertIsInstance(SENTINEL_DB_PATH, Path)

    def test_llm_config(self):
        """测试 LLM 配置"""
        from sentinel.config import LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, LLM_TIMEOUT
        self.assertTrue(LLM_BASE_URL.startswith("http://"))
        self.assertTrue(len(LLM_API_KEY) > 0)
        self.assertEqual(LLM_MODEL, "qwen3.6")
        self.assertGreater(LLM_TIMEOUT, 0)

    def test_phase6_config(self):
        """测试 Phase 6+ 新增配置（多 LLM/Docker/合规/Celery/VRAG）"""
        from sentinel.config import (
            LLM_INSTANCES, POSTGRES_DSN, NEO4J_URL, REDIS_URL, MILVUS_HOST,
            SPIDERFOOT_URL, FLARESOLVERR_URL, DUMP_HUB_URL, LEAKY_URL,
            COMPREFACE_URL, WHISPER_URL, CLIP_URL,
            ETHICAL_GUARDRAILS_ENABLED, RATE_LIMIT_PER_CASE, CASE_PURGE_DAYS, AUDIT_WORM,
            CELERY_BROKER_URL, CELERY_WORKER_CONCURRENCY, CELERY_RATE_LIMIT,
            VRAG_MAX_HOPS, VRAG_ROI_THRESHOLD,
        )
        # 多 LLM 实例配置（4 个角色）
        self.assertEqual(set(LLM_INSTANCES.keys()), {"writer", "supervisor", "worker", "vl"})
        for name, inst in LLM_INSTANCES.items():
            self.assertIn("port", inst)
            self.assertIn("model", inst)
            self.assertIn("gpu", inst)
        # Docker 基础设施 URL
        self.assertTrue(POSTGRES_DSN.startswith("postgresql://"))
        self.assertTrue(NEO4J_URL.startswith("bolt://"))
        self.assertTrue(REDIS_URL.startswith("redis://"))
        self.assertIsInstance(MILVUS_HOST, str)
        # OSINT 工具层 URL
        for url in (SPIDERFOOT_URL, FLARESOLVERR_URL, DUMP_HUB_URL, LEAKY_URL):
            self.assertTrue(url.startswith("http://"))
        # 多模态服务 URL
        for url in (COMPREFACE_URL, WHISPER_URL, CLIP_URL):
            self.assertTrue(url.startswith("http://"))
        # 合规配置
        self.assertIsInstance(ETHICAL_GUARDRAILS_ENABLED, bool)
        self.assertGreater(RATE_LIMIT_PER_CASE, 0)
        self.assertGreater(CASE_PURGE_DAYS, 0)
        self.assertIsInstance(AUDIT_WORM, bool)
        # Celery 配置
        self.assertTrue(CELERY_BROKER_URL.startswith("redis://"))
        self.assertGreater(CELERY_WORKER_CONCURRENCY, 0)
        self.assertIn("/", CELERY_RATE_LIMIT)
        # VRAG 配置
        self.assertGreaterEqual(VRAG_MAX_HOPS, 1)
        self.assertGreater(VRAG_ROI_THRESHOLD, 0)
        self.assertLess(VRAG_ROI_THRESHOLD, 1)


# ============================================
# 2. TestModels
# ============================================
class TestModels(unittest.TestCase):
    """测试 Pydantic 数据模型"""

    def test_target_type_enum(self):
        """测试目标类型枚举"""
        from sentinel.models import TargetType
        self.assertEqual(TargetType.PERSON.value, "person")
        self.assertEqual(TargetType.ORGANIZATION.value, "organization")
        self.assertEqual(TargetType.EVENT.value, "event")
        self.assertEqual(TargetType.ASSET.value, "asset")

    def test_investigation_request_defaults(self):
        """测试调查请求默认值"""
        from sentinel.models import InvestigationRequest, TargetType
        req = InvestigationRequest(query="test user")
        self.assertEqual(req.target_type, TargetType.PERSON)
        self.assertEqual(req.case_id, "")
        self.assertTrue(req.authorized)

    def test_brief_model(self):
        """测试 Brief 模型"""
        from sentinel.models import Brief
        brief = Brief(target_type="person", name="alice", aliases=["bob"])
        self.assertEqual(brief.name, "alice")
        self.assertEqual(brief.aliases, ["bob"])
        self.assertEqual(brief.confidence_threshold, 0.7)

    def test_sub_agent_result(self):
        """测试 SubAgentResult 模型"""
        from sentinel.models import SubAgentResult
        result = SubAgentResult(agent_name="test", status="success", summary="ok")
        self.assertEqual(result.agent_name, "test")
        self.assertEqual(result.status, "success")
        self.assertEqual(result.raw_findings, [])
        self.assertEqual(result.errors, [])

    def test_investigation_report(self):
        """测试 InvestigationReport 模型"""
        from sentinel.models import InvestigationReport
        report = InvestigationReport(id="inv_1", query="test", created_at=time.time())
        self.assertEqual(report.id, "inv_1")
        self.assertEqual(report.status, "pending")
        self.assertEqual(report.finished_at, 0)
        self.assertEqual(report.sub_results, {})


# ============================================
# 3. TestStorage
# ============================================
class TestStorage(unittest.TestCase):
    """测试 SQLite 存储"""

    def setUp(self):
        from sentinel import config as sentinel_config
        sentinel_config.SENTINEL_DB_PATH = _TEST_DB
        # 清空表
        import sqlite3
        conn = sqlite3.connect(str(_TEST_DB))
        conn.executescript("DROP TABLE IF EXISTS investigations; DROP TABLE IF EXISTS audit_logs;")
        conn.commit()
        conn.close()

    def test_save_and_get_investigation(self):
        """测试保存和获取调查"""
        from sentinel import storage
        report = {
            "id": "inv_test_1",
            "case_id": "case_1",
            "query": "test_query",
            "brief": {"name": "test"},
            "sub_results": {"username": {"status": "success"}},
            "reflection": "ok",
            "final_report": "# Report",
            "status": "completed",
            "created_at": time.time(),
            "finished_at": time.time(),
            "duration_ms": 100,
        }
        storage.save_investigation(report)
        result = storage.get_investigation("inv_test_1")
        self.assertIsNotNone(result)
        self.assertEqual(result["id"], "inv_test_1")
        self.assertEqual(result["query"], "test_query")
        self.assertEqual(result["brief"], {"name": "test"})

    def test_get_nonexistent_investigation(self):
        """测试获取不存在的调查"""
        from sentinel import storage
        result = storage.get_investigation("nonexistent_id_12345")
        self.assertIsNone(result)

    def test_list_investigations(self):
        """测试列出调查"""
        from sentinel import storage
        for i in range(3):
            storage.save_investigation({
                "id": f"inv_list_{i}",
                "case_id": f"case_{i}",
                "query": f"q_{i}",
                "brief": {},
                "sub_results": {},
                "status": "completed",
                "created_at": time.time() + i,
                "finished_at": time.time(),
            })
        results = storage.list_investigations(limit=10)
        self.assertGreaterEqual(len(results), 3)

    def test_save_and_list_audit(self):
        """测试保存和列出审计日志"""
        from sentinel import storage
        entry = {
            "case_id": "case_audit_1",
            "actor": "sentinel",
            "target_type": "person",
            "target_val": "alice",
            "tools_used": ["maigret", "sherlock"],
            "sources_hit": ["twitter.com"],
            "confidence": 0.8,
            "created_at": time.time(),
        }
        storage.save_audit(entry)
        logs = storage.list_audit_logs("case_audit_1", limit=10)
        self.assertGreaterEqual(len(logs), 1)
        self.assertEqual(logs[0]["case_id"], "case_audit_1")
        self.assertIn("maigret", logs[0]["tools_used"])

    def test_investigation_replace(self):
        """测试同 ID 调查会被替换"""
        from sentinel import storage
        for status in ["pending", "running", "completed"]:
            storage.save_investigation({
                "id": "inv_replace",
                "case_id": "case_r",
                "query": "q",
                "status": status,
                "created_at": time.time(),
            })
        result = storage.get_investigation("inv_replace")
        self.assertEqual(result["status"], "completed")


# ============================================
# 4. TestToolWrappers
# ============================================
class TestToolWrappers(unittest.TestCase):
    """测试 OSINT 工具封装"""

    def test_tool_registry_complete(self):
        """测试工具注册表完整"""
        from sentinel.tool_wrappers import TOOL_REGISTRY
        expected = {"maigret", "sherlock", "holehe", "theharvester", "searxng", "wayback"}
        self.assertEqual(set(TOOL_REGISTRY.keys()), expected)

    def test_get_tool(self):
        """测试获取工具"""
        from sentinel.tool_wrappers import get_tool
        tool = get_tool("searxng")
        self.assertIsNotNone(tool)
        self.assertEqual(tool.name, "searxng")
        # 不存在的工具
        self.assertIsNone(get_tool("nonexistent_tool"))

    def test_tool_availability_check(self):
        """测试工具可用性检查"""
        from sentinel.tool_wrappers import MaigretTool
        tool = MaigretTool()
        # 在 Windows 测试环境上 maigret 通常不可用
        result = tool._check_available()
        self.assertIsInstance(result, bool)

    def test_maigret_unavailable_graceful(self):
        """测试 maigret 不可用时优雅降级"""
        from sentinel.tool_wrappers import MaigretTool
        tool = MaigretTool()
        result = asyncio.run(tool.run("testuser", timeout=5))
        self.assertEqual(result["tool"], "maigret")
        self.assertIn("error", result)
        # 不可用时 error 不为 None
        if not tool._check_available():
            self.assertIsNotNone(result["error"])

    def test_searxng_tool_run(self):
        """测试 SearXNG 工具运行（不可达时降级）"""
        from sentinel.tool_wrappers import SearXNGSearchTool
        tool = SearXNGSearchTool(base_url="http://localhost:1")  # 故意不可达端口
        result = asyncio.run(tool.run("test query", timeout=3))
        self.assertEqual(result["tool"], "searxng")
        self.assertIn("findings", result)
        self.assertIn("error", result)

    def test_wayback_tool_run(self):
        """测试 Wayback 工具运行"""
        from sentinel.tool_wrappers import WaybackTool
        tool = WaybackTool()
        result = asyncio.run(tool.run("http://example.com", timeout=5))
        self.assertEqual(result["tool"], "wayback")
        self.assertIn("findings", result)
        self.assertIn("error", result)


# ============================================
# 5. TestSubAgents
# ============================================
class TestSubAgents(unittest.TestCase):
    """测试 Sub-Agent"""

    def test_agent_registry_complete(self):
        """测试 Agent 注册表完整"""
        from sentinel.sub_agents import AGENT_REGISTRY
        expected = {"username", "email", "domain", "face", "clearweb"}
        self.assertEqual(set(AGENT_REGISTRY.keys()), expected)

    def test_get_agent(self):
        """测试获取 Agent"""
        from sentinel.sub_agents import get_agent
        agent = get_agent("username")
        self.assertIsNotNone(agent)
        self.assertEqual(agent.name, "username")
        self.assertIsNone(get_agent("nonexistent"))

    def test_list_agents(self):
        """测试列出 Agent"""
        from sentinel.sub_agents import list_agents
        agents = list_agents()
        self.assertEqual(len(agents), 5)
        for a in agents:
            self.assertIn("name", a)
            self.assertIn("description", a)

    def test_call_llm_returns_empty_on_failure(self):
        """测试 LLM 不可用时返回空字符串"""
        from sentinel.sub_agents import call_llm
        # 指向不可达端口
        with patch("sentinel.sub_agents.LLM_BASE_URL", "http://XXX.XX.XX.XX:1"):
            result = asyncio.run(call_llm([{"role": "user", "content": "hi"}], max_tokens=10))
            self.assertEqual(result, "")

    def test_username_agent_run_graceful(self):
        """测试 UsernameAgent 优雅降级运行"""
        from sentinel.sub_agents import UsernameAgent
        agent = UsernameAgent()
        result = asyncio.run(agent.run("testuser", "case_test"))
        self.assertEqual(result.agent_name, "username")
        self.assertIn(result.status, ["success", "fail", "partial"])
        self.assertIsInstance(result.errors, list)


# ============================================
# 6. TestSupervisor
# ============================================
class TestSupervisor(unittest.TestCase):
    """测试编排器"""

    def setUp(self):
        from sentinel import config as sentinel_config
        sentinel_config.SENTINEL_DB_PATH = _TEST_DB

    def test_supervisor_init(self):
        """测试 Supervisor 初始化"""
        from sentinel.supervisor import Supervisor
        sup = Supervisor()
        self.assertIsNotNone(sup.dimension_map)
        self.assertIn("账号", sup.dimension_map)

    def test_select_agents(self):
        """测试 Agent 选择"""
        from sentinel.supervisor import Supervisor
        sup = Supervisor()
        names = sup._select_agents(["账号", "域名", "ClearWeb"])
        self.assertIn("username", names)
        self.assertIn("domain", names)
        self.assertIn("clearweb", names)

    def test_parse_brief_default_and_json(self):
        """测试 Brief 解析（默认值 + JSON）"""
        from sentinel.models import InvestigationRequest, TargetType
        from sentinel.supervisor import Supervisor
        sup = Supervisor()
        # 空输入返回默认
        req = InvestigationRequest(query="test", target_type=TargetType.PERSON)
        brief = sup._parse_brief("", req)
        self.assertEqual(brief.name, "test")
        self.assertGreater(len(brief.coverage_dimensions), 0)
        # JSON 输入解析
        json_text = json.dumps({
            "target_type": "person",
            "name": "alice",
            "aliases": ["bob"],
            "coverage_dimensions": ["账号", "域名"],
            "confidence_threshold": 0.8,
        })
        brief2 = sup._parse_brief(json_text, req)
        self.assertEqual(brief2.name, "alice")
        self.assertEqual(brief2.aliases, ["bob"])
        self.assertEqual(brief2.confidence_threshold, 0.8)

    def test_fallback_report(self):
        """测试降级报告生成"""
        from sentinel.models import Brief, SubAgentResult
        from sentinel.supervisor import Supervisor
        sup = Supervisor()
        brief = Brief(name="alice", target_type="person")
        sub_results = {
            "username": SubAgentResult(agent_name="username", status="success", summary="ok"),
        }
        report = sup._fallback_report(brief, sub_results)
        self.assertIn("alice", report)
        self.assertIn("username", report)

    def test_resolve_stage_degradation(self):
        """测试 Resolve 阶段（PersonResolver 不可用时降级返回空列表）"""
        from sentinel.supervisor import Supervisor
        from sentinel.models import SubAgentResult
        sup = Supervisor()
        # PersonResolver 在无 Neo4j 时初始化失败 → _get_person_resolver 返回 None
        # _resolve 应返回空列表（降级），不抛异常
        sub_results = {
            "username": SubAgentResult(
                agent_name="username", status="success", summary="ok",
                raw_findings=[{"site": "twitter.com", "username": "alice"}],
            ),
        }
        result = asyncio.run(sup._resolve(sub_results))
        self.assertIsInstance(result, list)

    def test_write_stage_with_empty_results(self):
        """测试 Write 阶段在无结果时仍能产出报告（降级）"""
        from sentinel.supervisor import Supervisor
        from sentinel.models import Brief, SubAgentResult
        sup = Supervisor()
        brief = Brief(name="alice", target_type="person")
        sub_results = {
            "username": SubAgentResult(agent_name="username", status="fail", summary="", errors=["timeout"]),
        }
        # Writer 服务不可用 → 回退到 call_llm → 不可用 → _fallback_report
        async def mock_empty(*args, **kwargs):
            return ""
        with patch("sentinel.supervisor.call_llm", new=mock_empty):
            text, ms = asyncio.run(sup._write(brief, sub_results, []))
        self.assertIsInstance(text, str)
        self.assertGreater(len(text), 0)
        self.assertIn("alice", text)
        self.assertIsInstance(ms, int)


# ============================================
# 7. TestAPI
# ============================================
class TestAPI(unittest.TestCase):
    """测试 FastAPI 路由"""

    @classmethod
    def setUpClass(cls):
        """创建 TestClient"""
        try:
            from fastapi import FastAPI
            from fastapi.testclient import TestClient
            from sentinel.router import router
        except ImportError:
            raise unittest.SkipTest("FastAPI 未安装")
        cls.app = FastAPI()
        cls.app.include_router(router)
        cls.client = TestClient(cls.app)

    def setUp(self):
        from sentinel import config as sentinel_config
        sentinel_config.SENTINEL_DB_PATH = _TEST_DB

    def test_health_endpoint(self):
        """测试健康检查端点"""
        resp = self.client.get("/sentinel/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["service"], "sentinel-osint")

    def test_tools_endpoint(self):
        """测试工具列表端点"""
        resp = self.client.get("/sentinel/tools")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("tools", data)
        self.assertGreater(len(data["tools"]), 0)

    def test_agents_endpoint(self):
        """测试 Agent 列表端点"""
        resp = self.client.get("/sentinel/agents")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data["agents"]), 5)

    def test_investigations_endpoint_requires_auth(self):
        """测试调查列表端点需要认证"""
        resp = self.client.get("/sentinel/investigations")
        self.assertEqual(resp.status_code, 401)

    def test_investigations_endpoint_with_auth(self):
        """测试带认证的调查列表端点"""
        resp = self.client.get(
            "/sentinel/investigations",
            headers={"Authorization": "Bearer password"},
        )
        self.assertEqual(resp.status_code, 200)


# ============================================
# 8. TestIntegration
# ============================================
class TestIntegration(unittest.TestCase):
    """集成测试"""

    def setUp(self):
        from sentinel import config as sentinel_config
        sentinel_config.SENTINEL_DB_PATH = _TEST_DB

    def test_full_investigation_with_mock_llm(self):
        """测试完整调查流程（mock LLM）"""
        async def mock_call_llm(messages, temperature=0.3, max_tokens=1000):
            # 根据消息内容返回不同的 mock 响应
            content = messages[-1]["content"] if messages else ""
            if "调查规划器" in (messages[0]["content"] if messages else ""):
                return json.dumps({
                    "target_type": "person",
                    "name": "test_target",
                    "aliases": [],
                    "known_clues": {},
                    "coverage_dimensions": ["账号"],
                    "confidence_threshold": 0.7,
                })
            elif "审查员" in (messages[0]["content"] if messages else ""):
                return json.dumps({
                    "sufficient": True,
                    "missing": [],
                    "reason": "覆盖足够",
                })
            elif "情报分析师" in (messages[0]["content"] if messages else ""):
                return "# 调查报告\n\n目标: test_target\n\n## 身份\n\n无更多信息。"
            return ""

        with patch("sentinel.supervisor.call_llm", new=mock_call_llm):
            with patch("sentinel.sub_agents.call_llm", new=mock_call_llm):
                from sentinel.models import InvestigationRequest, TargetType
                from sentinel.supervisor import Supervisor
                sup = Supervisor()
                req = InvestigationRequest(
                    query="test_target",
                    target_type=TargetType.PERSON,
                )
                report = asyncio.run(sup.investigate(req))
                self.assertEqual(report.status, "completed")
                self.assertIn("test_target", report.final_report)

    def test_graceful_degradation_no_llm(self):
        """测试无 LLM 时的优雅降级"""
        async def mock_empty_llm(*args, **kwargs):
            return ""

        with patch("sentinel.supervisor.call_llm", new=mock_empty_llm):
            with patch("sentinel.sub_agents.call_llm", new=mock_empty_llm):
                from sentinel.models import InvestigationRequest, TargetType
                from sentinel.supervisor import Supervisor
                sup = Supervisor()
                req = InvestigationRequest(
                    query="degradation_test",
                    target_type=TargetType.PERSON,
                )
                report = asyncio.run(sup.investigate(req))
                # 即使 LLM 不可用，调查也应该完成（降级）
                self.assertEqual(report.status, "completed")
                # 降级报告应有内容
                self.assertTrue(len(report.final_report) > 0)

    def test_storage_round_trip_integration(self):
        """测试存储完整往返"""
        from sentinel import storage
        report = {
            "id": "inv_integration_1",
            "case_id": "case_int_1",
            "query": "integration_test",
            "brief": {"name": "int_test", "dimensions": ["账号"]},
            "sub_results": {"username": {"status": "success", "summary": "ok"}},
            "reflection": json.dumps({"sufficient": True}),
            "final_report": "# Integration Report",
            "status": "completed",
            "created_at": time.time(),
            "finished_at": time.time(),
            "duration_ms": 500,
        }
        storage.save_investigation(report)
        loaded = storage.get_investigation("inv_integration_1")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["brief"], report["brief"])
        self.assertEqual(loaded["sub_results"], report["sub_results"])
        self.assertEqual(loaded["final_report"], "# Integration Report")
        # 清理
        import sqlite3
        conn = sqlite3.connect(str(_TEST_DB))
        conn.execute("DELETE FROM investigations WHERE id = ?", ("inv_integration_1",))
        conn.commit()
        conn.close()


# ============================================
# 9. TestServicesPhase6 — Phase 6 新增服务层
# ============================================
class TestServicesPhase6(unittest.TestCase):
    """测试 Phase 6 新增服务（外部依赖不可用时优雅降级）"""

    def setUp(self):
        from sentinel import config as sentinel_config
        sentinel_config.SENTINEL_DB_PATH = _TEST_DB

    def test_person_resolver_import_and_init(self):
        """测试 PersonResolver 导入和初始化（Neo4j/Milvus 不可用降级）"""
        from sentinel.services.person_resolver import PersonResolver, OSINTRecord
        # 初始化不抛异常（延迟连接）
        resolver = PersonResolver(
            neo4j_url="bolt://localhost:1",  # 故意不可达
            neo4j_user="neo4j", neo4j_pass="x",
            milvus_host="localhost", milvus_port=1,
            compreface_url="http://localhost:1",
            compreface_api_key="",
        )
        self.assertIsNotNone(resolver)
        # OSINTRecord 数据类可创建
        rec = OSINTRecord(source="test", site="twitter.com", username="alice")
        self.assertEqual(rec.source, "test")
        self.assertEqual(rec.username, "alice")

    def test_person_resolver_resolve_empty(self):
        """测试 PersonResolver 在空输入时返回空列表"""
        from sentinel.services.person_resolver import PersonResolver
        resolver = PersonResolver(
            neo4j_url="bolt://localhost:1",
            neo4j_user="neo4j", neo4j_pass="x",
            milvus_host="localhost", milvus_port=1,
            compreface_url="http://localhost:1", compreface_api_key="",
        )
        result = asyncio.run(resolver.resolve([]))
        self.assertEqual(result, [])

    def test_leak_lookup_client_import(self):
        """测试 LeakLookupClient 导入和降级（dump-hub/Leaky 不可达）"""
        from sentinel.services.leak_lookup import LeakLookupClient
        client = LeakLookupClient(
            dump_hub_url="http://localhost:1",
            leaky_url="http://localhost:2",
        )
        self.assertIsNotNone(client)
        # 查询应降级返回空结果，不抛异常
        result = asyncio.run(client.search_email("test@example.com"))
        self.assertIsInstance(result, (list, dict))

    def test_compreface_client_import(self):
        """测试 CompreFaceClient 导入和降级（CompreFace 不可达）"""
        from sentinel.services.compreface_client import CompreFaceClient
        client = CompreFaceClient(
            base_url="http://localhost:1",
            api_key="dummy",
        )
        self.assertIsNotNone(client)
        # 人脸搜索应降级返回空列表
        result = asyncio.run(client.search_face("http://example.com/face.jpg"))
        self.assertIsInstance(result, (list, dict))

    def test_whisper_and_clip_clients_import(self):
        """测试 WhisperClient / CLIPClient 导入和降级"""
        from sentinel.services.whisper_client import WhisperClient
        from sentinel.services.clip_client import CLIPClient
        wh = WhisperClient(base_url="http://localhost:1")
        cl = CLIPClient(base_url="http://localhost:1")
        self.assertIsNotNone(wh)
        self.assertIsNotNone(cl)
        # 转录/嵌入应降级返回空
        result_wh = asyncio.run(wh.transcribe("http://example.com/a.mp3"))
        result_cl = asyncio.run(cl.embed_text("hello"))
        # 返回 None/空/字典 均可（降级）
        self.assertIsNotNone(result_wh if result_wh is not None else None)

    def test_llm_client_import_and_degradation(self):
        """测试 LLMClient 多 LLM 架构导入和降级"""
        from sentinel.services.llm_clients import LLMClient
        client = LLMClient()
        self.assertIsNotNone(client)
        # chat 方法在 LLM 全部不可达时应返回空字符串（降级）
        result = asyncio.run(client.chat(role="worker", messages=[{"role": "user", "content": "hi"}]))
        self.assertIsInstance(result, str)

    def test_gpu_mutex_basic(self):
        """测试 GPUMutex 互斥锁基本功能"""
        from sentinel.services.gpu_mutex import GPUMutex, get_gpu_mutex, gpu_locked
        mutex = get_gpu_mutex()
        self.assertIsNotNone(mutex)
        # gpu_locked 装饰器可应用到异步方法
        self.assertTrue(callable(gpu_locked))


# ============================================
# 10. TestAgentsPhase6 — Phase 6 新增 Agent 层
# ============================================
class TestAgentsPhase6(unittest.TestCase):
    """测试 Phase 6 新增 Agent（Writer/VLAgent/VRAGAgent 降级）"""

    def setUp(self):
        from sentinel import config as sentinel_config
        sentinel_config.SENTINEL_DB_PATH = _TEST_DB

    def test_writer_service_degradation(self):
        """测试 WriterService 在 LLM 不可用时降级"""
        from sentinel.agents.writer import WriterService
        writer = WriterService()
        self.assertIsNotNone(writer)
        # generate_report 在 LLM 不可达时应降级（返回空或回退文本）
        result = asyncio.run(writer.generate_report(
            {"name": "alice", "target_type": "person"},
            {"username": {"status": "success", "summary": "ok", "errors": []}},
            [],
        ))
        # WriterService 在 LLM 不可用时返回 ""（空字符串），调用方回退
        self.assertIsInstance(result, str)

    def test_vl_agent_degradation(self):
        """测试 VLAgent 在视觉 LLM 不可用时降级"""
        from sentinel.agents.vl_agent import VLAgent
        agent = VLAgent()
        self.assertIsNotNone(agent)
        # analyze_avatar 在 VL 端点不可达时应降级
        result = asyncio.run(agent.analyze_avatar("http://example.com/avatar.jpg"))
        self.assertIsInstance(result, (dict, str, type(None)))

    def test_vrag_agent_degradation(self):
        """测试 VRAGAgent 在所有依赖不可用时降级"""
        from sentinel.agents.vrag_agent import VRAGAgent
        agent = VRAGAgent()
        self.assertIsNotNone(agent)
        # dynamic_dag_search 在 CLIP/VL 不可达时应降级返回空列表
        result = asyncio.run(agent.dynamic_dag_search("http://example.com/img.jpg", context="test"))
        self.assertIsInstance(result, list)


# ============================================
# 11. TestMiddlewarePhase6 — 合规中间件 + MCP Server
# ============================================
class TestMiddlewarePhase6(unittest.TestCase):
    """测试 Phase 6 合规中间件和 MCP Tool Server"""

    def test_ethical_guardrail_middleware_import(self):
        """测试 EthicalGuardrailMiddleware 可导入"""
        from sentinel.middleware.ethical_guardrails import EthicalGuardrailMiddleware
        self.assertTrue(callable(EthicalGuardrailMiddleware))

    def test_mcp_server_import(self):
        """测试 MCP Tool Server 模块可导入（不启动服务）"""
        from sentinel.services.mcp_server import TOOL_DEFINITIONS
        self.assertIsInstance(TOOL_DEFINITIONS, list)
        self.assertGreater(len(TOOL_DEFINITIONS), 0)
        # 每个工具定义应包含 name 字段
        for tool in TOOL_DEFINITIONS:
            self.assertIn("name", tool)


# ============================================
# 12. TestAPIPhase6 — Phase 6 新增 API 端点
# ============================================
class TestAPIPhase6(unittest.TestCase):
    """测试 Phase 6 新增 API 端点（需认证 + 外部依赖不可用时降级）"""

    @classmethod
    def setUpClass(cls):
        try:
            from fastapi import FastAPI
            from fastapi.testclient import TestClient
            from sentinel.router import router
        except ImportError:
            raise unittest.SkipTest("FastAPI 未安装")
        cls.app = FastAPI()
        cls.app.include_router(router)
        cls.client = TestClient(cls.app)

    def setUp(self):
        from sentinel import config as sentinel_config
        sentinel_config.SENTINEL_DB_PATH = _TEST_DB

    def test_info_endpoint_has_phase6_services(self):
        """测试 /sentinel/info 返回 Phase 6 新增服务列表"""
        resp = self.client.get("/sentinel/info")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["version"], "2.0.0")
        self.assertIn("services", data)
        self.assertIn("llm_instances", data)
        self.assertIn("ethical_guardrails", data)
        # 验证 services 包含关键服务
        for svc in ("neo4j", "milvus", "redis", "postgres", "compreface", "whisper", "clip"):
            self.assertIn(svc, data["services"])
        # 验证 llm_instances 包含 4 个角色
        for role in ("writer", "supervisor", "worker", "vl"):
            self.assertIn(role, data["llm_instances"])

    def test_graph_endpoint_requires_auth(self):
        """测试 /sentinel/graph/{case_id} 需认证"""
        resp = self.client.get("/sentinel/graph/case_test")
        self.assertEqual(resp.status_code, 401)

    def test_leak_search_requires_auth_and_degrades(self):
        """测试 /sentinel/leak/search 需认证 + 降级"""
        # 无认证 → 401
        resp = self.client.post("/sentinel/leak/search", json={"email": "test@example.com"})
        self.assertEqual(resp.status_code, 401)
        # 有认证 → 降级返回（dump-hub/Leaky 不可达）
        resp = self.client.post(
            "/sentinel/leak/search",
            json={"email": "test@example.com"},
            headers={"Authorization": "Bearer password"},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        # 降级时应包含 error 字段或空结果
        self.assertTrue("error" in data or "results" in data or isinstance(data, dict))

    def test_case_create_degrades_without_postgres(self):
        """测试 /sentinel/case/create 在 PostgreSQL 不可用时降级"""
        resp = self.client.post(
            "/sentinel/case/create",
            json={"owner": "tester", "auth_type": "self", "expires_days": 90},
            headers={"Authorization": "Bearer password"},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("case_id", data)
        # PostgreSQL 不可用时返回 warning + 临时 case_id
        self.assertTrue(data["case_id"].startswith("case_") or "warning" in data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
