#!/bin/bash
set -e

echo "[*] Waiting for PostgreSQL..."
until pg_isready -h postgres -U postgres -q; do
  sleep 1
done
echo "[*] PostgreSQL ready."

# startup.py calls flask_migrate.upgrade('../db/') internally — no separate step needed
echo "[*] Starting SDTP server on :8080"
cd /app/bin
python3 startup.py
