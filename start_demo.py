"""
Simple Demo Startup Script
Just starts the main server for immediate demo
"""

import uvicorn
import sys
import os

if __name__ == "__main__":
    print("🚀 Starting GhostVoice Demo Server...")
    print("📍 Server will be available at: http://localhost:8081")
    print("🎯 Demo pages:")
    print("   • Main Demo: http://localhost:8081/demo")
    print("   • Staff Dashboard: http://localhost:8081/staff/dashboard") 
    print("   • Customer Demo: http://localhost:8081/demo/customer")
    print("\n⏳ Starting server... (this may take a few seconds)")
    
    try:
        # Start the FastAPI server on port 8081 to avoid conflicts
        uvicorn.run(
            "drive_thru_main:app",
            host="0.0.0.0",
            port=8081,
            reload=False,
            log_level="info",
            access_log=True
        )
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Server failed to start: {e}")
        print("\n🔧 Troubleshooting:")
        print("1. Make sure port 8081 is not in use")
        print("2. Check if all dependencies are installed")
        print("3. Try running: python -m uvicorn drive_thru_main:app --host 0.0.0.0 --port 8081")