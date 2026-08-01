#!/bin/bash
# SENTINEL-OSINT 泄露数据导入脚本
# 扫描 /data/leaks/raw/ 下的 CSV 文件，按 100 万行切块，通过 dump-hub API 批量导入。
# 支持断点续传：已导入分块记录在状态文件中，重跑时自动跳过。
set -euo pipefail

RAW_DIR="${LEAKS_RAW_DIR:-/data/leaks/raw}"
PROCESSED_DIR="${LEAKS_PROCESSED_DIR:-/data/leaks/processed}"
STATE_FILE="${STATE_FILE:-/data/leaks/.import_state}"
CHUNK_LINES="${CHUNK_LINES:-1000000}"
DUMP_HUB_URL="${DUMP_HUB_URL:-http://localhost:8001/api/import}"
CHUNK_DIR="${PROCESSED_DIR}/chunks"

mkdir -p "$PROCESSED_DIR" "$CHUNK_DIR"
touch "$STATE_FILE"

import_chunk() {
    local chunk="$1"
    local base
    base=$(basename "$chunk")
    # 已导入则跳过（断点续传）
    if grep -Fxq "$base" "$STATE_FILE"; then
        echo "[skip] $base already imported"
        return 0
    fi

    echo "[import] $base ..."
    local http_code
    http_code=$(curl -s -o /dev/null -w "%{http_code}" \
        -X POST "$DUMP_HUB_URL" \
        -H "Content-Type: text/csv" \
        --data-binary "@$chunk")

    if [ "$http_code" -ge 200 ] && [ "$http_code" -lt 300 ]; then
        echo "$base" >> "$STATE_FILE"
        echo "[ok]   $base imported (HTTP $http_code)"
    else
        echo "[fail] $base HTTP $http_code, will retry on next run"
        return 1
    fi
}

shopt -s nullglob
csv_files=("$RAW_DIR"/*.csv)

if [ ${#csv_files[@]} -eq 0 ]; then
    echo "No CSV files found in $RAW_DIR"
    exit 0
fi

for csv in "${csv_files[@]}"; do
    fname=$(basename "$csv")
    echo "==> Processing $fname"

    # 切分为 100 万行的块
    split -l "$CHUNK_LINES" -d -a 4 "$csv" "$CHUNK_DIR/${fname}.chunk."

    for chunk in "$CHUNK_DIR/${fname}.chunk."*; do
        if ! import_chunk "$chunk"; then
            echo "Stopping due to import error on $chunk"
            exit 1
        fi
    done
done

echo "泄露数据导入完成"
