#!/bin/bash
# 等待服务启动并检查健康
for i in $(seq 1 15); do
    sleep 3
    HEALTH=$(curl -s --max-time 3 -H "X-API-Key: password" http://localhost:9000/langgraph/health 2>/dev/null)
    if [ -n "$HEALTH" ]; then
        echo "[$i] $HEALTH"
        exit 0
    fi
    echo "[$i] waiting..."
done
echo "Service did not start within 45s"
exit 1
