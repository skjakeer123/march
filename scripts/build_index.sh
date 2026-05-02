#!/usr/bin/env bash
set -euo pipefail

ROOT="/Users/jayanthiboddu/Documents/Sartup Applications/Insurance Application"

source "$ROOT/.venv/bin/activate"
python -m retrieval.build_index \
  --records "$ROOT/outputs/ingestion/records" \
  --out "$ROOT/outputs/index"

echo "Index built at $ROOT/outputs/index"



















