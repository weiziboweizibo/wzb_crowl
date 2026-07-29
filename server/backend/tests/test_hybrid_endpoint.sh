#!/bin/bash
# 测试 /hybrid/parse_document HTTP 端点
# 在服务器上执行

API_KEY = "password"
BASE_URL="http://localhost:9000"

echo "=============================================="
echo "  测试 /hybrid/parse_document HTTP 端点"
echo "=============================================="

# 1. 创建测试 DOCX 文件
echo "===== 1. 创建测试 DOCX 文件 ====="
source /root/pet_ai_backend/.doc_parser_venv/bin/activate
python -c "
from docx import Document
doc = Document()
doc.add_heading('Crowl HTTP 测试', level=1)
doc.add_paragraph('这是通过 HTTP 端点上传的测试文档。')
doc.add_paragraph('包含中英文 mixed content 和数字 42。')
table = doc.add_table(rows=2, cols=2)
table.cell(0, 0).text = 'Name'
table.cell(0, 1).text = 'Value'
table.cell(1, 0).text = 'Crowl'
table.cell(1, 1).text = '2026'
doc.save('/tmp/test_http.docx')
print('DOCX created: /tmp/test_http.docx')
"

# 2. 上传 DOCX 文件
echo ""
echo "===== 2. 上传 DOCX 文件到 /hybrid/parse_document ====="
RESP=$(curl -s --max-time 300 -X POST "$BASE_URL/hybrid/parse_document" \
    -H "X-API-Key: $API_KEY" \
    -F "file=@/tmp/test_http.docx" \
    -F "backend=auto" \
    -F "max_pages=50")
echo "Response: $RESP"

# 3. 验证响应
echo ""
echo "===== 3. 验证响应 ====="
SUCCESS=$(echo "$RESP" | python -c "import json,sys; d=json.load(sys.stdin); print('true' if d.get('success') else 'false')")
BACKEND=$(echo "$RESP" | python -c "import json,sys; d=json.load(sys.stdin); print(d.get('backend',''))")
TEXT_LEN=$(echo "$RESP" | python -c "import json,sys; d=json.load(sys.stdin); print(len(d.get('text','')))")
DURATION=$(echo "$RESP" | python -c "import json,sys; d=json.load(sys.stdin); print(d.get('duration_ms',0))")
echo "success: $SUCCESS"
echo "backend: $BACKEND"
echo "text_len: $TEXT_LEN"
echo "duration_ms: $DURATION"

if [ "$SUCCESS" = "true" ]; then
    echo "[PASS] DOCX HTTP 解析成功"
else
    echo "[FAIL] DOCX HTTP 解析失败"
fi

# 4. 创建并上传测试 PDF 文件
echo ""
echo "===== 4. 创建并上传测试 PDF 文件 ====="
python -c "
from reportlab.pdfgen import canvas
c = canvas.Canvas('/tmp/test_http.pdf')
c.drawString(100, 750, 'Crowl PDF HTTP Test')
c.drawString(100, 730, 'Hello from PDF upload test')
c.drawString(100, 710, 'Numbers: 12345, 67890')
c.save()
print('PDF created: /tmp/test_http.pdf')
"

echo ""
echo "===== 5. 上传 PDF 文件到 /hybrid/parse_document ====="
RESP=$(curl -s --max-time 300 -X POST "$BASE_URL/hybrid/parse_document" \
    -H "X-API-Key: $API_KEY" \
    -F "file=@/tmp/test_http.pdf" \
    -F "backend=auto" \
    -F "max_pages=50")
echo "Response: $RESP"

# 6. 验证 PDF 响应
echo ""
echo "===== 6. 验证 PDF 响应 ====="
SUCCESS=$(echo "$RESP" | python -c "import json,sys; d=json.load(sys.stdin); print('true' if d.get('success') else 'false')")
BACKEND=$(echo "$RESP" | python -c "import json,sys; d=json.load(sys.stdin); print(d.get('backend',''))")
TEXT_LEN=$(echo "$RESP" | python -c "import json,sys; d=json.load(sys.stdin); print(len(d.get('text','')))")
DURATION=$(echo "$RESP" | python -c "import json,sys; d=json.load(sys.stdin); print(d.get('duration_ms',0))")
echo "success: $SUCCESS"
echo "backend: $BACKEND"
echo "text_len: $TEXT_LEN"
echo "duration_ms: $DURATION"

if [ "$SUCCESS" = "true" ]; then
    echo "[PASS] PDF HTTP 解析成功"
else
    echo "[FAIL] PDF HTTP 解析失败"
fi

echo ""
echo "=============================================="
echo "  HTTP 端点测试完成"
echo "=============================================="
