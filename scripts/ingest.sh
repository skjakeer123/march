#!/usr/bin/env bash
set -euo pipefail

ROOT="/Users/jayanthiboddu/Documents/Sartup Applications/Insurance Application"

source "$ROOT/.venv/bin/activate"
python -m ingestion_agent.ingest \
  --source "$ROOT" \
  --out "$ROOT/outputs/ingestion" \
  --max-pages 2

echo "Ingestion complete. Outputs in $ROOT/outputs/ingestion"



















