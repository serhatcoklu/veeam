#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
  python3 -m venv venv
  ./venv/bin/pip install --upgrade pip >/dev/null
  ./venv/bin/pip install -r requirements.txt
fi

echo "Starting Veeam ONE AI Command Center on http://0.0.0.0:8099"
exec ./venv/bin/python -m uvicorn server:app --host 0.0.0.0 --port 8099
