"""Startup script to launch both MCP server and Streamlit UI."""

import subprocess
import sys
import time
import os
from pathlib import Path

def check_port(port):
    """Check if a port is in use."""
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    return result == 0

def main():
    print("="*60)
    print("🚀 Finance Risk Review Agent - Startup")
    print("="*60)
    print()
    
    # Check ports
    if check_port(8000):
        print("⚠️  Port 8000 is already in use (MCP server may be running)")
    else:
        print("✓ Port 8000 is available")
    
    if check_port(8501):
        print("⚠️  Port 8501 is already in use (Streamlit may be running)")
    else:
        print("✓ Port 8501 is available")
    
    print()
    print("Starting services...")
    print()
    
    # Start MCP server
    print("1. Starting MCP Server on http://127.0.0.1:8000")
    mcp_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "mcp_server.app:app", 
         "--host", "127.0.0.1", "--port", "8000"],
        cwd=Path(__file__).parent.parent,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    # Wait a bit for server to start
    time.sleep(3)
    
    # Start Streamlit
    print("2. Starting Streamlit UI on http://localhost:8501")
    streamlit_process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "streamlit_app.py"],
        cwd=Path(__file__).parent.parent,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    print()
    print("="*60)
    print("✅ Services Started!")
    print("="*60)
    print()
    print("📍 Access Points:")
    print("   • Streamlit UI: http://localhost:8501")
    print("   • MCP Server API: http://127.0.0.1:8000")
    print("   • API Docs: http://127.0.0.1:8000/docs")
    print()
    print("Press Ctrl+C to stop all services")
    print()
    
    try:
        # Wait for both processes
        mcp_process.wait()
        streamlit_process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Stopping services...")
        mcp_process.terminate()
        streamlit_process.terminate()
        mcp_process.wait()
        streamlit_process.wait()
        print("✅ Services stopped")

if __name__ == "__main__":
    main()


