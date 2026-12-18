#!/usr/bin/env bash
set -euo pipefail

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi

. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

MODE="${1:-api}"
if [ "$MODE" = "ui" ]; then
  python -m streamlit run ui/streamlit_app.py --server.address 127.0.0.1 --server.port 8501
elif [ "$MODE" = "api" ]; then
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
else
  echo "Usage: ./run.sh [api|ui]" >&2
  exit 2
fi
