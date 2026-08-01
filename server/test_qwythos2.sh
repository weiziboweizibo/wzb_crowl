#!/bin/bash
echo "=== lms import help ==="
lms import --help 2>&1 | head -20
echo ""
echo "=== lms ls ==="
lms ls 2>&1 | head -20
echo ""
echo "=== lms load help ==="
lms load --help 2>&1 | head -30
