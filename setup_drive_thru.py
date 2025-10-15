#!/usr/bin/env python3
"""
GhostVoice Drive-Thru Setup and Demo Runner
Complete setup script for the drive-thru ordering system
"""

import asyncio
import subprocess
import sys
import time
import os
from pathlib import Path

def print_banner():
    """Print startup banner"""
    print("\n" + "="*80)
    print("🎤 GhostVoice Drive-Thru AI Assistant - Setup & Demo")
    print("="*80)
    print("Transform your existing GhostVoice system into a complete")
    print("drive-thru ordering solution with AI-powered voice recognition!")
    print("="*80 + "\n")

def check_requirements():
    """Check if required packages are installed"""
    print("📋 Checking requirements...")
    
    required_packages = [
        "fastapi", "uvicorn", "websockets", "httpx", 
        "sounddevice", "numpy", "pydantic"
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        print("Installing missing packages...")
        
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", 
                "-r", "requirements_drive_thru.txt"
            ])
            print("✅ All packages installed successfully!")
        except subprocess.CalledProcessError:
            print("❌ Failed to install packages. Please install manually:")
            print(f"   pip install {' '.join(missing_packages)}")
            return False
    
    return True

def start_menu_api():
    """Start the menu API server"""
    print("\n🍔 Starting Menu API server...")
    
    try:
        # Start menu API in background
        menu_process = subprocess.Popen([
            sys.executable, "menu_api.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Give it time to start
        time.sleep(3)
        
        # Check if it's running
        if menu_process.poll() is None:
            print("✅ Menu API server started on http://localhost:8001")
            return menu_process
        else:
            print("❌ Failed to start Menu API server")
            return None
            
    except Exception as e:
        print(f"❌ Error starting Menu API: {e}")
        return None

def start_main_system():
    """Start the main drive-thru system"""
    print("\n🚗 Starting Drive-Thru AI system...")
    
    try:
        # Start main system
        main_process = subprocess.Popen([
            sys.executable, "drive_thru_main.py"
        ])
        
        time.sleep(5)
        
        if main_process.poll() is None:
            print("✅ Drive-Thru AI system started on http://localhost:8000")
            return main_process
        else:
            print("❌ Failed to start Drive-Thru AI system")
            return None
            
    except Exception as e:
        print(f"❌ Error starting main system: {e}")
        return None

def run_tests():
    """Run basic system tests"""
    print("\n🧪 Running system tests...")
    
    test_files = [
        "menu_api.py",
        "drive_thru_dialog.py", 
        "pos_integration.py",
        "order_management.py",
        "restaurant_monitoring.py"
    ]
    
    for test_file in test_files:
        if os.path.exists(test_file):
            print(f"Testing {test_file}...")
            try:
                result = subprocess.run([
                    sys.executable, test_file
                ], capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    print(f"✅ {test_file} - PASSED")
                else:
                    print(f"❌ {test_file} - FAILED")
                    print(f"   Error: {result.stderr}")
            except subprocess.TimeoutExpired:
                print(f"⏰ {test_file} - TIMEOUT")
            except Exception as e:
                print(f"❌ {test_file} - ERROR: {e}")

def print_demo_instructions():
    """Print demo usage instructions"""
    print("\n" + "="*80)
    print("🎉 SYSTEM READY! Here's how to use your Drive-Thru AI:")
    print("="*80)
    
    print("\n📱 WEB DEMO:")
    print("   Visit: http://localhost:8000/demo")
    print("   Try typing customer orders like:")
    print("   • 'I'll take a classic burger with american cheese'")
    print("   • 'make it a combo'")
    print("   • 'that's it'")
    print("   • 'yes'")
    
    print("\n🆕 ON-DEMAND VOICE ORDERING:")
    print("   Staff Dashboard: http://localhost:8000/staff/dashboard")
    print("   Customer Demo: http://localhost:8000/demo/customer")
    print("   Features:")
    print("   • Generate QR codes for instant voice ordering")
    print("   • Customers scan QR code when staff are busy")
    print("   • AI calls customer phone within 30 seconds")
    print("   • No app required - works with any phone camera")
    print("   • Perfect for busy periods and accessibility")
    
    print("\n📊 MONITORING DASHBOARD:")
    print("   Visit: http://localhost:8000/dashboard")
    print("   Real-time metrics and analytics")
    
    print("\n🔧 API ENDPOINTS:")
    print("   • Menu API: http://localhost:8001/")
    print("   • Order Status: http://localhost:8000/orders/")
    print("   • Analytics: http://localhost:8000/analytics/")
    print("   • WebSocket: ws://localhost:8000/ws/drive_thru/lane_1")
    
    print("\n🎯 PRODUCTION INTEGRATION:")
    print("   1. Connect to your POS system (Toast/Square/Aloha)")
    print("   2. Deploy edge audio gateway to intercom hardware")
    print("   3. Configure real STT/TTS providers (OpenAI/ElevenLabs)")
    print("   4. Set up staff dashboard for monitoring")
    
    print("\n📁 KEY FILES:")
    print("   • drive_thru_main.py - Main system integration")
    print("   • menu_api.py - Restaurant menu and pricing")
    print("   • order_management.py - Complete order workflow")
    print("   • pos_integration.py - POS system adapters")
    print("   • edge_audio_gateway.py - Hardware audio bridge")
    
    print("\n💡 CUSTOMIZATION:")
    print("   • Edit menu items in menu_api.py")
    print("   • Modify dialog prompts in drive_thru_dialog.py") 
    print("   • Add POS integrations in pos_integration.py")
    print("   • Configure monitoring in restaurant_monitoring.py")
    
    print("\n" + "="*80)
    print("🚀 Ready to revolutionize your drive-thru with AI!")
    print("="*80 + "\n")

def cleanup(processes):
    """Cleanup running processes"""
    print("\n🧹 Cleaning up...")
    
    for process in processes:
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
                print("✅ Process terminated cleanly")
            except subprocess.TimeoutExpired:
                process.kill()
                print("🔪 Process force killed")

def main():
    """Main setup and demo runner"""
    print_banner()
    
    # Check if we're in the right directory
    if not os.path.exists("menu_api.py"):
        print("❌ Please run this script from the GhostVoice_OrderHandler directory")
        return
    
    # Check requirements
    if not check_requirements():
        print("❌ Requirements check failed. Please install missing packages.")
        return
    
    # Option to run tests
    response = input("\n🧪 Run system tests first? (y/N): ").lower().strip()
    if response in ['y', 'yes']:
        run_tests()
    
    # Start services
    processes = []
    
    try:
        # Start menu API
        menu_process = start_menu_api()
        if menu_process:
            processes.append(menu_process)
        
        # Start main system  
        main_process = start_main_system()
        if main_process:
            processes.append(main_process)
        
        if processes:
            print_demo_instructions()
            
            # Keep running until user stops
            input("\n⏸️  Press Enter to stop the system...")
        else:
            print("❌ Failed to start system components")
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Shutdown requested...")
    
    finally:
        cleanup(processes)
        print("👋 GhostVoice Drive-Thru AI Demo stopped. Thanks for trying it!")

if __name__ == "__main__":
    main()