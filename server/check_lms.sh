#!/bin/bash
export PATH=$PATH:/root/.lmstudio/bin:/usr/local/bin
echo "=== lms status ==="
lms status 2>&1
echo ""
echo "=== lms ps ==="
lms ps 2>&1
echo ""
echo "=== lms server status ==="
lms server status 2>&1
