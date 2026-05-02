#!/bin/bash

# Startup script for Insurance Application Backend
# This script ensures the correct Python version (3.12) is used

set -e  # Exit on error

# Change to application directory
cd "$(dirname "$0")"

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Verify Python 3.12 venv
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Creating with Python 3.12..."
    python3.12 -m venv .venv
    .venv/bin/pip install --upgrade pip
    .venv/bin/pip install -r requirements.txt
fi

# Verify Python version
PYTHON_VERSION=$(.venv/bin/python --version)
echo "✅ Using: $PYTHON_VERSION"

if [[ ! $PYTHON_VERSION == *"3.12"* ]] && [[ ! $PYTHON_VERSION == *"3.11"* ]] && [[ ! $PYTHON_VERSION == *"3.10"* ]]; then
    echo "⚠️  Warning: Python 3.10+ required. Found: $PYTHON_VERSION"
    echo "   Recreating virtual environment..."
    rm -rf .venv
    python3.12 -m venv .venv
    .venv/bin/pip install --upgrade pip
    .venv/bin/pip install -r requirements.txt
fi

# Start backend server
echo "🚀 Starting Insurance Application Backend on port 8000..."
echo "📍 Backend will be available at: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Use explicit path to avoid shell aliases
.venv/bin/python -m uvicorn backend.api:app --host 0.0.0.0 --port 8000 --reload
