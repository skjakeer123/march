#!/usr/bin/env bash
set -euo pipefail

ROOT="/Users/jayanthiboddu/Documents/Sartup Applications/Insurance Application"

source "$ROOT/.venv/bin/activate"
streamlit run "$ROOT/ui/streamlit_app.py"



















