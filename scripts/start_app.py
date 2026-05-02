#!/usr/bin/env python3
"""
Startup script to run both backend and frontend servers.
"""
import subprocess
import sys
import time
import os
from pathlib import Path

def check_backend_running():
    """Check if the backend is already running."""
    try:
        import requests
        response = requests.get("http://localhost:8000/", timeout=2)
        return response.status_code == 200
    except:
        return False

def start_backend():
    """Start the FastAPI backend server."""
    print("🚀 Starting backend server...")
    backend_cmd = [sys.executable, "-m", "uvicorn", "backend.api:app", "--reload", "--port", "8000"]
    return subprocess.Popen(backend_cmd, cwd=Path.cwd())

def start_frontend():
    """Start the React frontend development server."""
    print("🚀 Starting frontend server...")
    ui_dir = Path.cwd() / "ui"
    
    # Check if node_modules exists
    if not (ui_dir / "node_modules").exists():
        print("📦 Installing frontend dependencies...")
        npm_install = subprocess.run(["npm", "install"], cwd=ui_dir)
        if npm_install.returncode != 0:
            print("❌ Failed to install frontend dependencies")
            return None
    
    frontend_cmd = ["npm", "start"]
    return subprocess.Popen(frontend_cmd, cwd=ui_dir)

def main():
    """Main function to start both servers."""
    print("🏥 PolicyAdvise - Starting Integrated Application")
    print("=" * 50)
    
    # Check if backend is already running
    if check_backend_running():
        print("✅ Backend server already running on http://localhost:8000")
        backend_process = None
    else:
        backend_process = start_backend()
        if backend_process:
            print("✅ Backend server started on http://localhost:8000")
            # Wait a moment for backend to start
            time.sleep(3)
        else:
            print("❌ Failed to start backend server")
            return
    
    # Start frontend
    frontend_process = start_frontend()
    if frontend_process:
        print("✅ Frontend server starting on http://localhost:3000")
    else:
        print("❌ Failed to start frontend server")
        if backend_process:
            backend_process.terminate()
        return
    
    print("\n🎉 Application is starting!")
    print("📊 Backend API: http://localhost:8000")
    print("🌐 Frontend UI: http://localhost:3000")
    print("📚 API Docs: http://localhost:8000/docs")
    print("\nPress Ctrl+C to stop both servers")
    
    try:
        # Wait for both processes
        if backend_process:
            backend_process.wait()
        if frontend_process:
            frontend_process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down servers...")
        if backend_process:
            backend_process.terminate()
        if frontend_process:
            frontend_process.terminate()
        print("✅ Servers stopped")

if __name__ == "__main__":
    main()

