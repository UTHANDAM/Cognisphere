"""
run_cognisphere.py - Production Launcher for CogniSphere 2036.
Starts the FastAPI backend & Command Center on port 8090.
"""

import os
import sys
import uvicorn

# Ensure the cognisphere/backend directory is on python path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

if __name__ == "__main__":
    print("=" * 70)
    print("⚡ COGNISPHERE 2036: AUTONOMOUS OPERATIONS INTELLIGENCE PLATFORM")
    print("   Team: WORLDSMITHS | BUILD 2036 (11th TiE Global Summit 2026)")
    print("   Track: Frontier 01 — Applied AI & Agentic Intelligence")
    print("=" * 70)
    print("🚀 Launching Command Center Console on: http://localhost:8090")
    print("📖 FastAPI Interactive Documentation:   http://localhost:8090/docs")
    print("=" * 70)
    
    uvicorn.run("main:app", host="127.0.0.1", port=8090, reload=False, app_dir=backend_dir)
