#!/bin/bash
set -e
sudo -u postgres psql -c 'CREATE DATABASE frs;' 2>/dev/null || echo 'frs already exists'
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD 'password';" 2>/dev/null || true
echo 'FRS_DB_READY'
