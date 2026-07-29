#!/bin/bash
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  sleep 10
  status=$(curl -s --max-time 5 -H 'X-API-Key: password' http://localhost:9000/admin/status | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("running"), d.get("llama_server_count"))')
  echo "[$i] $status"
  if echo "$status" | grep -q 'True 1'; then
    echo 'MODEL_READY'
    break
  fi
done
