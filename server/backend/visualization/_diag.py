#!/usr/bin/env python3
"""可视化事件总线诊断脚本"""
import sys
sys.path.insert(0, '/root/pet_ai_backend')

try:
    from visualization.event_bus import visualization_bus
    print('[OK] visualization_bus imported successfully')
    print(f'  Nodes: {len(visualization_bus._nodes)}')
    print(f'  Subscribers: {len(visualization_bus._subscribers)}')

    # 测试 ensure_main_agent
    main_id = visualization_bus.ensure_main_agent()
    print(f'  Main agent ID: {main_id}')

    # 测试 tool_start
    visualization_bus.emit_event({
        'type': 'tool_start',
        'name': 'test_tool',
        'args': {'query': 'test'}
    })
    print(f'  After tool_start, Nodes: {len(visualization_bus._nodes)}')
    for nid, node in visualization_bus._nodes.items():
        print(f'    Node: {node.get("name")} (type={node.get("type")}, status={node.get("status")})')

    # 测试 lifecycle 作为 sub_event
    visualization_bus.emit_event({
        'type': 'sub_event',
        'parent_tool': 'sub_agent',
        'event': {
            'type': 'lifecycle',
            'action': 'start',
            'agent_id': 'test1234567890',
            'task': 'test task',
            'model': 'qwen3.6',
            'depth': 1,
        }
    })
    print(f'  After lifecycle sub_event, Nodes: {len(visualization_bus._nodes)}')
    for nid, node in visualization_bus._nodes.items():
        print(f'    Node: {node.get("name")} (type={node.get("type")}, status={node.get("status")})')

    # 测试 thinking_chunk 作为 sub_event
    visualization_bus.emit_event({
        'type': 'sub_event',
        'parent_tool': 'sub_agent',
        'event': {
            'type': 'thinking_chunk',
            'content': 'test thinking'
        }
    })
    print(f'  After thinking_chunk sub_event')

    # 测试 reply_chunk 作为 sub_event
    visualization_bus.emit_event({
        'type': 'sub_event',
        'parent_tool': 'sub_agent',
        'event': {
            'type': 'reply_chunk',
            'content': 'test reply'
        }
    })
    print(f'  After reply_chunk sub_event')

    # 测试 lifecycle end
    visualization_bus.emit_event({
        'type': 'sub_event',
        'parent_tool': 'sub_agent',
        'event': {
            'type': 'lifecycle',
            'action': 'end',
            'agent_id': 'test1234567890',
            'elapsed': 10.5,
            'steps': 3,
        }
    })
    print(f'  After lifecycle end, Nodes: {len(visualization_bus._nodes)}')
    for nid, node in visualization_bus._nodes.items():
        print(f'    Node: {node.get("name")} (type={node.get("type")}, status={node.get("status")}, thinking={len(node.get("thinking", ""))}, reply={len(node.get("reply", ""))})')

    print('\n[DONE] All tests passed')

except Exception as e:
    import traceback
    print(f'[ERROR] {type(e).__name__}: {e}')
    traceback.print_exc()
