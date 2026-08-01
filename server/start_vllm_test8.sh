#!/bin/bash
# Kill any existing vllm processes
pkill -f "vllm serve" || true
sleep 3

# Start the test
nohup bash /tmp/test_vllm_direct.sh > /tmp/vllm_test_output8.log 2>&1 &
echo "Started with PID: $!"
echo "Log: /tmp/vllm_test_output8.log"
