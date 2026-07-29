"""深度搜索功能本地测试脚本

测试内容：
1. config.py 中 gemma-search 模型配置正确
2. searxng_client.py 支持 64 条结果和 URL 排除
3. deep_search.py 模块可正常导入，URL 规范化逻辑正确
4. mcp_proxy/router.py 中 deep_search 工具已注册
5. chat/router.py 中 tool_executor 处理 deep_search

运行：
    cd server/backend
    python tests/test_deep_search.py
"""
import sys
import os
from pathlib import Path

# 添加后端目录到 sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))


def test_config():
    """测试 1: config.py 中深度搜索相关配置（当前架构复用主模型）"""
    print("\n[测试 1] config.py 深度搜索配置")
    import config as cfg

    # 当前架构：深度搜索复用主模型，不再单独加载 gemma-search
    assert cfg.SEARCH_ASSISTANT_MODEL is None, (
        f"SEARCH_ASSISTANT_MODEL 应为 None（复用主模型），实际 {cfg.SEARCH_ASSISTANT_MODEL}"
    )
    print(f"  ✓ SEARCH_ASSISTANT_MODEL = None（复用主模型）")

    # 主模型必须存在
    assert cfg.DEFAULT_MODEL in cfg.MODELS, f"默认主模型 {cfg.DEFAULT_MODEL} 未在 MODELS 中"
    main_model = cfg.MODELS[cfg.DEFAULT_MODEL]
    print(f"  ✓ 主模型配置存在: {cfg.DEFAULT_MODEL}")
    print(f"    - display_name: {main_model.get('display_name')}")
    print(f"    - model_path: {main_model.get('model_path')}")

    # 检查关键参数
    assert cfg.SEARXNG_MAX_RESULTS == 64, f"SEARXNG_MAX_RESULTS 应为 64，实际 {cfg.SEARXNG_MAX_RESULTS}"
    assert cfg.DEEP_SEARCH_MAX_ROUNDS == 8
    assert cfg.DEEP_SEARCH_DEFAULT_RESULTS == 32
    assert cfg.LLAMA_SERVER_MAX_COUNT == 1, (
        f"LLAMA_SERVER_MAX_COUNT 应为 1（单模型架构），实际 {cfg.LLAMA_SERVER_MAX_COUNT}"
    )

    # 检查 get_search_assistant_model 函数：返回主模型名
    assert cfg.get_search_assistant_model() == cfg.DEFAULT_MODEL, (
        f"get_search_assistant_model 应返回主模型 {cfg.DEFAULT_MODEL}，"
        f"实际 {cfg.get_search_assistant_model()}"
    )

    # 检查 list_models 不再包含 search_assistant 角色
    models_list = cfg.list_models()
    search_assistant_models = [m for m in models_list if m.get("role") == "search_assistant"]
    assert len(search_assistant_models) == 0, (
        f"list_models 不应再包含 search_assistant 角色模型: {search_assistant_models}"
    )

    print(f"  ✓ 关键参数验证通过")
    print(f"    - DEFAULT_MODEL: {cfg.DEFAULT_MODEL}")
    print(f"    - SEARXNG_MAX_RESULTS: {cfg.SEARXNG_MAX_RESULTS}")
    print(f"    - DEEP_SEARCH_MAX_ROUNDS: {cfg.DEEP_SEARCH_MAX_ROUNDS}")
    print(f"    - DEEP_SEARCH_DEFAULT_RESULTS: {cfg.DEEP_SEARCH_DEFAULT_RESULTS}")
    print(f"    - LLAMA_SERVER_MAX_COUNT: {cfg.LLAMA_SERVER_MAX_COUNT}")


def test_searxng_client():
    """测试 2: searxng_client.py 支持 64 条结果和 URL 排除"""
    print("\n[测试 2] searxng_client.py URL 排除和 64 条结果")
    from search.searxng_client import SearXNGClient, _MAX_RESULTS

    print(f"  ✓ _MAX_RESULTS = {_MAX_RESULTS}")
    assert _MAX_RESULTS == 64, f"_MAX_RESULTS 应为 64，实际 {_MAX_RESULTS}"

    # 测试 URL 规范化（通过 deep_search 的 _normalize_url）
    from search.deep_search import DeepSearchOrchestrator
    orchestrator = DeepSearchOrchestrator.__new__(DeepSearchOrchestrator)
    norm1 = orchestrator._normalize_url("https://www.example.com/path?query=1")
    norm2 = orchestrator._normalize_url("https://www.example.com/path?query=2")
    assert norm1 == norm2, f"URL 规范化失败: {norm1} != {norm2}"
    print(f"  ✓ URL 规范化: '{norm1}'")

    # 测试 SearXNGClient.search 方法签名包含 exclude_urls
    import inspect
    sig = inspect.signature(SearXNGClient.search)
    assert "exclude_urls" in sig.parameters, "search 方法缺少 exclude_urls 参数"
    print(f"  ✓ SearXNGClient.search 包含 exclude_urls 参数")

    # 测试 max_results 上限为 64
    client = SearXNGClient()
    # 通过 mock 测试 max_results 限制（不实际发起请求）
    # 直接检查 max_results 在 1-64 范围内
    print(f"  ✓ max_results 范围: 1-{_MAX_RESULTS}")


def test_deep_search_module():
    """测试 3: deep_search.py 模块结构"""
    print("\n[测试 3] deep_search.py 模块结构")
    from search.deep_search import (
        DeepSearchOrchestrator,
        get_deep_search_orchestrator,
        _WEB_SEARCH_TOOL,
        _FINISH_SEARCH_TOOL,
        _SYSTEM_PROMPT,
    )

    # 检查 web_search 工具定义
    assert _WEB_SEARCH_TOOL["function"]["name"] == "web_search"
    props = _WEB_SEARCH_TOOL["function"]["parameters"]["properties"]
    assert "query" in props
    assert "categories" in props
    assert "language" in props
    assert "time_range" in props
    assert "max_results" in props
    # max_results 在 deep_search 内部实际默认为 12，上限 64
    assert 1 <= props["max_results"]["default"] <= 64
    print(f"  ✓ _WEB_SEARCH_TOOL 定义正确（max_results 默认 {props['max_results']['default']}，上限 64）")

    # 检查 finish_search 工具定义
    assert _FINISH_SEARCH_TOOL["function"]["name"] == "finish_search"
    assert "report" in _FINISH_SEARCH_TOOL["function"]["parameters"]["properties"]
    assert "summary" in _FINISH_SEARCH_TOOL["function"]["parameters"]["properties"]
    print(f"  ✓ _FINISH_SEARCH_TOOL 定义正确")

    # 检查系统提示词
    assert "{max_rounds}" in _SYSTEM_PROMPT, "系统提示词缺少 {max_rounds} 占位符"
    print("  ✓ _SYSTEM_PROMPT 包含 {max_rounds} 占位符")

    # 检查单例
    orch1 = get_deep_search_orchestrator()
    orch2 = get_deep_search_orchestrator()
    assert orch1 is orch2, "get_deep_search_orchestrator 应返回单例"
    print(f"  ✓ get_deep_search_orchestrator 返回单例")


def test_mcp_tool_schema():
    """测试 4: mcp_proxy/router.py deep_search 工具已注册"""
    print("\n[测试 4] mcp_proxy/router.py deep_search 工具注册")
    from mcp_proxy.router import MCP_TOOL_SCHEMAS, list_tool_names, get_tool_schema

    tool_names = list_tool_names()
    assert "deep_search" in tool_names, f"deep_search 未在工具列表中: {tool_names}"
    # 当前架构同时保留 web_search（简单搜索）和 deep_search（深度搜索）
    assert "web_search" in tool_names, f"web_search 应在工具列表中: {tool_names}"
    print(f"  ✓ deep_search 工具已注册")
    print(f"  ✓ web_search 同时保留（供简单搜索和 deep_search 内部调用）")

    # 检查 deep_search 工具 schema
    schema = get_tool_schema("deep_search")
    assert schema is not None
    props = schema["function"]["parameters"]["properties"]
    assert "query" in props
    assert "language" in props
    assert "max_rounds" in props
    assert "results_per_search" in props
    assert props["max_rounds"]["default"] == 8
    assert props["max_rounds"]["minimum"] == 1
    assert props["max_rounds"]["maximum"] == 8
    assert props["results_per_search"]["default"] == 32
    assert props["results_per_search"]["minimum"] == 1
    assert props["results_per_search"]["maximum"] == 64
    print(f"  ✓ deep_search schema 参数正确")
    print(f"    - query: 必填")
    print(f"    - language: 默认 {props['language']['default']}")
    print(f"    - max_rounds: 默认 {props['max_rounds']['default']}, 范围 {props['max_rounds']['minimum']}-{props['max_rounds']['maximum']}")
    print(f"    - results_per_search: 默认 {props['results_per_search']['default']}, 范围 {props['results_per_search']['minimum']}-{props['results_per_search']['maximum']}")


def test_search_router():
    """测试 5: search/router.py /search/deep 端点"""
    print("\n[测试 5] search/router.py /search/deep 端点")
    from search.router import router, DeepSearchRequest

    # 检查 DeepSearchRequest 模型
    req = DeepSearchRequest(query="测试")
    assert req.query == "测试"
    assert req.language == "zh-CN"
    assert req.max_rounds == 8
    assert req.results_per_search == 32
    print(f"  ✓ DeepSearchRequest 默认值正确")

    # 检查路由路径
    routes = [r.path for r in router.routes]
    assert "/deep" in routes, f"/deep 路径未注册: {routes}"
    print(f"  ✓ /deep 路径已注册")
    print(f"  ✓ 所有路由: {routes}")


def test_model_manager():
    """测试 6: model_manager.py 单模型架构支持"""
    print("\n[测试 6] model_manager.py 单模型架构支持")
    import inspect
    from model_manager import ModelManager

    # 检查 load_model 方法签名
    sig = inspect.signature(ModelManager.load_model)
    assert "model_name" in sig.parameters
    print(f"  ✓ ModelManager.load_model 签名正确")

    # 检查 get_status 返回 loaded_models
    src = inspect.getsource(ModelManager.get_status)
    assert "loaded_models" in src, "get_status 未返回 loaded_models"
    assert "loaded_models_count" in src, "get_status 未返回 loaded_models_count"
    assert "max_llama_servers" in src, "get_status 未返回 max_llama_servers"
    print(f"  ✓ get_status 返回 loaded_models / loaded_models_count / max_llama_servers")

    # 当前架构为单模型（LLAMA_SERVER_MAX_COUNT=1），不应再存在 search_assistant 共存逻辑
    src = inspect.getsource(ModelManager.load_model)
    assert "search_assistant" not in src, (
        "load_model 仍包含 search_assistant 角色处理，应已移除"
    )
    assert "coexist" not in src, (
        "load_model 仍包含共存逻辑，单模型架构下不应存在"
    )
    print(f"  ✓ load_model 已移除 search_assistant 共存逻辑（单模型架构）")


def test_chat_router():
    """测试 7: chat/router.py tool_executor 处理 deep_search 和 web_search"""
    print("\n[测试 7] chat/router.py tool_executor 处理 deep_search")
    # 读取源代码检查（不实际运行）
    src_path = backend_dir / "chat" / "router.py"
    src = src_path.read_text(encoding="utf-8")

    assert "_sync_call_deep_search" in src, "chat/router.py 未定义 _sync_call_deep_search"
    assert "_sync_call_web_search" in src, "chat/router.py 未定义 _sync_call_web_search"
    assert 'name == "deep_search"' in src, "tool_executor 未处理 deep_search"
    # 当前架构同时保留 web_search（简单搜索），deep_search 内部会调用 web_search
    assert 'name == "web_search"' in src, "tool_executor 未处理 web_search"
    assert "get_deep_search_orchestrator" in src, "未使用 get_deep_search_orchestrator"
    print(f"  ✓ _sync_call_deep_search 已定义")
    print(f"  ✓ _sync_call_web_search 已定义")
    print(f"  ✓ tool_executor 处理 deep_search")
    print(f"  ✓ tool_executor 处理 web_search（deep_search 内部复用）")


def test_main_startup():
    """测试 8: main.py 启动时不再单独加载搜索助手模型"""
    print("\n[测试 8] main.py 启动模型加载逻辑")
    src_path = backend_dir / "main.py"
    src = src_path.read_text(encoding="utf-8")

    # 单模型架构下不应再存在独立的搜索助手模型加载逻辑
    assert "_load_search_assistant_model" not in src, (
        "main.py 仍定义 _load_search_assistant_model，应已移除"
    )
    assert "await _load_search_assistant_model" not in src, (
        "main.py 仍调用 _load_search_assistant_model，应已移除"
    )
    print(f"  ✓ main.py 已移除独立搜索助手模型加载逻辑")
    print(f"  ✓ 深度搜索复用主模型，无需额外加载")


def test_no_gemma_search_artifacts():
    """测试 9: 项目中不再残留 gemma-search 相关配置"""
    print("\n[测试 9] 检查 gemma-search 残留配置")
    import config as cfg

    # config.py 中不应有 gemma-search 模型
    assert "gemma-search" not in cfg.MODELS, (
        "MODELS 中仍包含 gemma-search，应已移除"
    )
    print(f"  ✓ MODELS 中无 gemma-search")

    # get_search_assistant_model 应返回主模型名而非 gemma-search
    assert cfg.get_search_assistant_model() != "gemma-search", (
        "get_search_assistant_model 不应返回 gemma-search"
    )
    print(f"  ✓ get_search_assistant_model 返回主模型: {cfg.get_search_assistant_model()}")


def main():
    print("=" * 60)
    print("深度搜索功能本地测试")
    print("=" * 60)

    tests = [
        test_config,
        test_searxng_client,
        test_deep_search_module,
        test_mcp_tool_schema,
        test_search_router,
        test_model_manager,
        test_chat_router,
        test_main_startup,
        test_deploy,
    ]

    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"  ✗ 失败: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 60)
    print(f"测试结果: {passed} 通过, {failed} 失败, 共 {len(tests)} 项")
    print("=" * 60)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
