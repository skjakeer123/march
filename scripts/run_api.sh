#!/usr/bin/env bash
set -euo pipefail

ROOT="/Users/jayanthiboddu/Documents/Sartup Applications/Insurance Application"

source "$ROOT/.venv/bin/activate"
uvicorn api.server:app --host 127.0.0.1 --port 8000 --reload



















