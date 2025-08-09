#!/usr/bin/env python3
"""
Travel Partner App Launcher
Quick script to start the Travel Partner Application
"""

import subprocess
import sys
import time
import requests
from pathlib import Path

def check_flow_engine():
    """Check if the Flow Engine is running"""
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        return response.status_code == 200
    except:
        return False

def start_flow_engine():
    """Start the Flow Engine if not running"""
    if not check_flow_engine():
        print("🔧 Flow Engine not detected. Starting Flow Engine...")
        backend_path = Path(__file__).parent.parent / "backend"
        if backend_path.exists():
            try:
                subprocess.Popen([
                    sys.executable, "-m", "uvicorn", "main:app", 
                    "--reload", "--host", "0.0.0.0", "--port", "8000"
                ], cwd=backend_path)
                
                # Wait for Flow Engine to start
                print("⏳ Waiting for Flow Engine to start...")
                for i in range(30):  # Wait up to 30 seconds
                    if check_flow_engine():
                        print("✅ Flow Engine is running!")
                        return True
                    time.sleep(1)
                    
                print("⚠️  Flow Engine may not have started properly")
                return False
            except Exception as e:
                print(f"❌ Failed to start Flow Engine: {e}")
                return False
        else:
            print("❌ Backend directory not found!")
            return False
    else:
        print("✅ Flow Engine is already running!")
        return True

def start_travel_app():
    """Start the Travel Partner Application"""
    print("🚀 Starting Travel Partner Application...")
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", "main:app", 
            "--reload", "--host", "0.0.0.0", "--port", "8080"
        ])
    except KeyboardInterrupt:
        print("\n👋 Travel Partner Application stopped!")
    except Exception as e:
        print(f"❌ Failed to start Travel Partner Application: {e}")

def main():
    print("✈️🤖 Travel Partner Application Launcher")
    print("=" * 50)
    
    # Install dependencies if needed
    try:
        import fastapi, uvicorn, httpx, pydantic
    except ImportError:
        print("📦 Installing required dependencies...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    
    # Start Flow Engine
    if not start_flow_engine():
        print("❌ Cannot start Travel Partner App without Flow Engine")
        print("💡 Please start the Flow Engine manually:")
        print("   cd ../backend && uvicorn main:app --reload --host 0.0.0.0 --port 8000")
        return
    
    time.sleep(2)  # Give Flow Engine a moment to fully initialize
    
    # Start Travel Partner App
    print("\n🌟 Travel Partner Application will be available at:")
    print("   Frontend: http://localhost:8080")
    print("   API Docs: http://localhost:8080/docs")
    print("   Health:   http://localhost:8080/health")
    print("\n💡 Press Ctrl+C to stop the application\n")
    
    start_travel_app()

if __name__ == "__main__":
    main()
