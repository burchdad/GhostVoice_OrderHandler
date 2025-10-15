"""
Production-Ready Demo Launcher for GhostVoice On-Demand Ordering
Handles dependencies, starts services, and provides demo URLs
"""

import sys
import subprocess
import importlib
import asyncio
import time
from pathlib import Path

def check_and_install_dependencies():
    """Check and install required dependencies"""
    
    required_packages = [
        'fastapi',
        'uvicorn',
        'websockets', 
        'qrcode',
        'pillow',
        'httpx',
        'pydantic',
        'sounddevice',
        'soundfile',
        'scipy'
    ]
    
    missing_packages = []
    
    print("🔍 Checking dependencies...")
    
    for package in required_packages:
        try:
            # Handle special cases
            if package == 'pillow':
                importlib.import_module('PIL')
            elif package == 'qrcode':
                importlib.import_module('qrcode')
            else:
                importlib.import_module(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} (missing)")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n📦 Installing missing packages: {', '.join(missing_packages)}")
        try:
            subprocess.check_call([
                sys.executable, '-m', 'pip', 'install', 
                *missing_packages
            ])
            print("✅ All dependencies installed!")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install dependencies: {e}")
            return False
    
    return True

def check_system_imports():
    """Test that all system modules import correctly"""
    
    print("\n🧪 Testing system imports...")
    
    try:
        import on_demand_ordering
        print("✅ on_demand_ordering")
        
        import staff_interface
        print("✅ staff_interface")
        
        import order_management
        print("✅ order_management")
        
        import restaurant_monitoring  
        print("✅ restaurant_monitoring")
        
        import menu_api
        print("✅ menu_api")
        
        # Test main system (might have optional dependencies)
        try:
            import drive_thru_main
            print("✅ drive_thru_main")
        except ImportError as e:
            print(f"⚠️ drive_thru_main has optional dependencies: {e}")
            print("   (System will work in reduced mode)")
        
        return True
        
    except ImportError as e:
        print(f"❌ System import failed: {e}")
        return False

async def test_qr_generation():
    """Test QR code generation functionality"""
    
    print("\n🔗 Testing QR code generation...")
    
    try:
        from on_demand_ordering import OnDemandOrderingManager
        
        manager = OnDemandOrderingManager()
        qr_id, qr_code_base64 = manager.generate_qr_code(
            "demo_location", "register", "demo_reg_01"
        )
        
        print(f"✅ QR Code generated: {qr_id}")
        print(f"   Base64 length: {len(qr_code_base64)} characters")
        
        return True
        
    except Exception as e:
        print(f"❌ QR generation failed: {e}")
        return False

def start_demo_servers():
    """Start the demo servers"""
    
    print("\n🚀 Starting demo servers...")
    
    # Start menu API server
    print("📋 Starting Menu API server on port 8001...")
    menu_process = subprocess.Popen([
        sys.executable, "menu_api.py"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Give menu API time to start
    time.sleep(3)
    
    # Start main drive-thru server
    print("🎤 Starting Main Drive-Thru server on port 8000...")
    main_process = subprocess.Popen([
        sys.executable, "drive_thru_main.py"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Give main server time to start
    time.sleep(5)
    
    return menu_process, main_process

def print_demo_instructions():
    """Print comprehensive demo instructions"""
    
    print("\n" + "="*80)
    print("🎉 PRODUCTION DEMO READY!")
    print("="*80)
    
    print("\n📱 DEMO INTERFACES:")
    print("┌─────────────────────────────────────────────────────────────────────────┐")
    print("│  🏠 MAIN DEMO:           http://localhost:8000/demo                    │")
    print("│  👥 STAFF DASHBOARD:     http://localhost:8000/staff/dashboard         │")
    print("│  📱 CUSTOMER DEMO:       http://localhost:8000/demo/customer           │")
    print("│  📊 SYSTEM STATUS:       http://localhost:8000/                       │")
    print("└─────────────────────────────────────────────────────────────────────────┘")
    
    print("\n🎯 DEMO SCENARIOS:")
    
    print("\n1️⃣ TRADITIONAL DRIVE-THRU DEMO:")
    print("   • Visit: http://localhost:8000/demo")
    print("   • Type customer orders:")
    print("     - 'I'll take a classic burger with american cheese'")
    print("     - 'make it a combo'")
    print("     - 'that's it'")
    print("     - 'yes'")
    
    print("\n2️⃣ ON-DEMAND VOICE ORDERING DEMO:")
    print("   • Visit: http://localhost:8000/staff/dashboard")
    print("   • Generate QR code for 'demo_location', 'register', 'reg_01'")
    print("   • Scan QR code with your phone camera")
    print("   • Enter phone number and test voice ordering flow")
    
    print("\n3️⃣ CUSTOMER EXPERIENCE DEMO:")
    print("   • Visit: http://localhost:8000/demo/customer")
    print("   • See the customer-facing experience")
    print("   • Test QR code generation and scanning")
    
    print("\n📋 STAFF TRAINING:")
    print("   • Staff Dashboard shows real-time statistics")
    print("   • Generate QR codes for any station type")
    print("   • Monitor active voice orders")
    print("   • Print QR codes for physical placement")
    
    print("\n🔧 PRODUCTION INTEGRATION:")
    print("   • Set up Twilio account for real phone calls")
    print("   • Configure voice AI providers (OpenAI, ElevenLabs)")
    print("   • Connect to actual POS systems")
    print("   • Deploy to production servers")
    
    print("\n⚡ KEY FEATURES DEMONSTRATED:")
    print("   ✅ QR code generation and scanning")
    print("   ✅ Voice ordering workflow simulation")
    print("   ✅ Staff dashboard and monitoring")
    print("   ✅ Real-time order tracking")
    print("   ✅ Mobile-optimized interfaces")
    print("   ✅ Accessibility features")
    
    print("\n💡 BUSINESS VALUE:")
    print("   📈 Eliminates customer wait times")
    print("   📈 Provides accessibility for all customers")
    print("   📈 Maintains service during staff shortages")
    print("   📈 Captures orders that would otherwise be lost")
    print("   📈 Improves customer satisfaction")
    
    print("\n" + "="*80)
    print("🎪 READY FOR DEMO - OPEN THE LINKS ABOVE TO START!")
    print("="*80)

async def main():
    """Main demo launcher"""
    
    print("🚀 GhostVoice Production Demo Launcher")
    print("="*50)
    
    # Check dependencies
    if not check_and_install_dependencies():
        print("❌ Dependency check failed. Please install manually.")
        return
    
    # Test system imports
    if not check_system_imports():
        print("❌ System import test failed.")
        return
    
    # Test QR generation
    if not await test_qr_generation():
        print("❌ QR generation test failed.")
        return
    
    print("\n✅ All systems check passed!")
    
    try:
        # Start servers
        menu_process, main_process = start_demo_servers()
        
        # Print demo instructions
        print_demo_instructions()
        
        print("\n🔄 Servers running... Press Ctrl+C to stop")
        
        # Keep running until interrupted
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down servers...")
            menu_process.terminate()
            main_process.terminate()
            print("✅ Demo stopped.")
    
    except Exception as e:
        print(f"❌ Demo startup failed: {e}")
        print("\n🔧 Manual startup:")
        print("1. python menu_api.py")
        print("2. python drive_thru_main.py") 
        print("3. Visit http://localhost:8000/demo")

if __name__ == "__main__":
    asyncio.run(main())