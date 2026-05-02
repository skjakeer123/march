#!/bin/bash

# Startup script for Insurance Application Backend
# This script activates the virtual environment and starts the backend server

cd "$(dirname "$0")"

echo "🚀 Starting Insurance Application Backend..."
echo ""

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Check if google-genai is installed
if ! python -c "import google.genai" 2>/dev/null; then
    echo "📦 Installing google-genai dependency..."
    pip install google-genai
    echo "✅ Dependencies installed"
fi

# Check for GOOGLE_API_KEY
if [ -z "$GOOGLE_API_KEY" ]; then
    echo ""
    echo "⚠️  WARNING: GOOGLE_API_KEY environment variable is not set!"
    echo "The application will fail to start without it."
    echo ""
    echo "To set it, run:"
    echo "  export GOOGLE_API_KEY='your-api-key-here'"
    echo ""
    read -p "Press Enter to continue anyway, or Ctrl+C to exit..."
fi

# Start the backend server
echo ""
echo "🌟 Starting backend server on http://0.0.0.0:8000"
echo "📝 API docs available at http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python -m uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000

