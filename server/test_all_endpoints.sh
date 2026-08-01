#!/bin/bash
# 测试所有 SENTINEL 端点
API_KEY="password"
AUTH="Authorization: Bearer $API_KEY"
JSON_TYPE="Content-Type: application/json"

echo "========================================"
echo "1. /sentinel/info"
echo "========================================"
curl -s --max-time 10 http://localhost:9000/sentinel/info | python3 -m json.tool 2>/dev/null || echo "FAILED"

echo ""
echo "========================================"
echo "2. /sentinel/case/create (PostgreSQL)"
echo "========================================"
curl -s --max-time 10 -X POST http://localhost:9000/sentinel/case/create \
  -H "$AUTH" -H "$JSON_TYPE" \
  -d '{"owner":"tester","auth_type":"self","expires_days":90}' | python3 -m json.tool 2>/dev/null || echo "FAILED"

echo ""
echo "========================================"
echo "3. /sentinel/leak/search (dump_hub + leaky)"
echo "========================================"
curl -s --max-time 15 -X POST http://localhost:9000/sentinel/leak/search \
  -H "$AUTH" -H "$JSON_TYPE" \
  -d '{"email":"test@example.com"}' | python3 -m json.tool 2>/dev/null || echo "FAILED"

echo ""
echo "========================================"
echo "4. /sentinel/face/search (compreface)"
echo "========================================"
curl -s --max-time 15 -X POST http://localhost:9000/sentinel/face/search \
  -H "$AUTH" -H "$JSON_TYPE" \
  -d '{"image_url":"http://example.com/face.jpg"}' | python3 -m json.tool 2>/dev/null || echo "FAILED"

echo ""
echo "========================================"
echo "5. /sentinel/graph/testcase (Neo4j)"
echo "========================================"
curl -s --max-time 10 -w "\nHTTP_CODE=%{http_code}" http://localhost:9000/sentinel/graph/testcase \
  -H "$AUTH" | head -5

echo ""
echo "========================================"
echo "6. /sentinel/vrag/search (CLIP)"
echo "========================================"
curl -s --max-time 15 -X POST http://localhost:9000/sentinel/vrag/search \
  -H "$AUTH" -H "$JSON_TYPE" \
  -d '{"image_url":"http://example.com/img.jpg","context":"test"}' | python3 -m json.tool 2>/dev/null || echo "FAILED"

echo ""
echo "========================================"
echo "7. MCP /tools/list"
echo "========================================"
curl -s --max-time 5 http://localhost:8003/tools/list | python3 -m json.tool 2>/dev/null | head -30 || echo "FAILED"

echo ""
echo "========================================"
echo "8. MCP /health"
echo "========================================"
curl -s --max-time 5 http://localhost:8003/health | python3 -m json.tool 2>/dev/null || echo "FAILED"
