#!/bin/bash
# SENTINEL-OSINT 端到端压测脚本
# 模拟 10 个并发调查任务，调用 supervisor /api/investigate，并采集系统资源占用。
set -euo pipefail

CONCURRENCY="${CONCURRENCY:-10}"
SUPERVISOR_URL="${SUPERVISOR_URL:-http://localhost:8000/api/investigate}"
DURATION="${DURATION:-60}"
RESULT_DIR="${RESULT_DIR:-/tmp/sentinel_benchmark}"

mkdir -p "$RESULT_DIR"

# 压测用的调查 payload 模板
PAYLOAD='{"target":"example@test.com","scope":"email,phone,username","depth":3}'

echo "=== SENTINEL-OSINT 端到端压测 ==="
echo "并发数: $CONCURRENCY"
echo "目标:   $SUPERVISOR_URL"
echo "时长:   ${DURATION}s"
echo

# 后台资源采集
collect_stats() {
    local out="$1"
    echo "timestamp,cpu,mem_used_mb,net_rx_kb,net_tx_kb" > "$out"
    local prev_rx=0 prev_tx=0
    for i in $(seq 1 "$DURATION"); do
        local cpu mem rx tx
        cpu=$(top -bn1 | awk '/%Cpu/ {print 100 - $8}' | head -n1)
        mem=$(free -m | awk '/Mem:/ {printf "%.1f", $3}')
        read -r rx tx <<< "$(awk -v p_rx="$prev_rx" -v p_tx="$prev_tx" '
            /eth0:/ {rx=$2; tx=$10}
            END {print rx-p_rx, tx-p_tx}' /proc/net/dev)"
        prev_rx=$(awk '/eth0:/ {print $2}' /proc/net/dev)
        prev_tx=$(awk '/eth0:/ {print $10}' /proc/net/dev)
        echo "$(date +%s),$cpu,$mem,$((rx/1024)),$((tx/1024))" >> "$out"
        sleep 1
    done
}

STATS_FILE="$RESULT_DIR/stats.csv"
collect_stats "$STATS_FILE" &
STATS_PID=$!
echo "资源采集 PID: $STATS_PID"

# 并发发送调查请求
echo "启动 $CONCURRENCY 个并发调查任务..."
pids=()
for i in $(seq 1 "$CONCURRENCY"); do
    (
        for j in $(seq 1 100); do
            curl -s -o "$RESULT_DIR/resp_${i}_${j}.txt" -w "%{http_code} %{time_total}s\n" \
                -X POST "$SUPERVISOR_URL" \
                -H "Content-Type: application/json" \
                -d "$PAYLOAD" \
                | tee -a "$RESULT_DIR/timing_${i}.log" || true
            sleep 0.5
        done
    ) &
    pids+=($!)
done

# 等待压测结束
for pid in "${pids[@]}"; do
    wait "$pid" 2>/dev/null || true
done

wait "$STATS_PID" 2>/dev/null || true

echo
echo "=== 压测结果 ==="
echo "资源占用统计: $STATS_FILE"
echo "平均 CPU: $(awk -F, 'NR>1 {s+=$2; n++} END {if(n>0) printf "%.1f%%\n", s/n; else print "N/A"}' "$STATS_FILE")"
echo "平均内存: $(awk -F, 'NR>1 {s+=$3; n++} END {if(n>0) printf "%.0f MB\n", s/n; else print "N/A"}' "$STATS_FILE")"
echo "响应统计:"
cat "$RESULT_DIR"/timing_*.log 2>/dev/null | awk '{print $1}' | sort | uniq -c
echo "压测完成"
