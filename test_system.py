"""
Quick system test to verify all components are working
"""

import asyncio
import httpx

async def test_system_components():
    """Test all system components"""
    
    print("🧪 Testing GhostVoice System Components...")
    print("="*50)
    
    async with httpx.AsyncClient() as client:
        
        # Test 1: Main system status
        print("\n1️⃣ Testing Main System...")
        try:
            response = await client.get("http://localhost:8081/")
            if response.status_code == 200:
                print("✅ Main system running")
            else:
                print(f"❌ Main system error: {response.status_code}")
        except Exception as e:
            print(f"❌ Main system connection failed: {e}")
        
        # Test 2: Menu API
        print("\n2️⃣ Testing Menu API...")
        try:
            response = await client.get("http://localhost:8001/menu/search?query=burger")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Menu API working - found {len(data.get('items', []))} items")
            else:
                print(f"❌ Menu API error: {response.status_code}")
        except Exception as e:
            print(f"❌ Menu API connection failed: {e}")
        
        # Test 3: QR Code Generation
        print("\n3️⃣ Testing QR Code Generation...")
        try:
            response = await client.post("http://localhost:8081/qr/generate", json={
                "location_id": "test_location",
                "station_type": "register",
                "station_id": "test_reg_01"
            })
            if response.status_code == 200:
                data = response.json()
                print(f"✅ QR Code generation working - ID: {data.get('qr_id', 'unknown')}")
            else:
                print(f"❌ QR Code generation error: {response.status_code}")
                print(f"   Response: {response.text}")
        except Exception as e:
            print(f"❌ QR Code generation failed: {e}")
        
        # Test 4: Voice Request Flow
        print("\n4️⃣ Testing Voice Request Flow...")
        try:
            # First generate a QR code
            qr_response = await client.post("http://localhost:8081/qr/generate", json={
                "location_id": "flow_test",
                "station_type": "register", 
                "station_id": "flow_reg_01"
            })
            
            if qr_response.status_code == 200:
                qr_data = qr_response.json()
                qr_id = qr_data.get('qr_id')
                
                # Test voice request
                voice_response = await client.post("http://localhost:8081/order/voice-request", json={
                    "qr_id": qr_id,
                    "customer_phone": "+1234567890"
                })
                
                if voice_response.status_code == 200:
                    voice_data = voice_response.json()
                    print(f"✅ Voice request flow working - Status: {voice_data.get('status')}")
                else:
                    print(f"❌ Voice request error: {voice_response.status_code}")
            else:
                print("❌ Voice request flow failed - QR generation failed")
                
        except Exception as e:
            print(f"❌ Voice request flow failed: {e}")
        
        # Test 5: Location Stats
        print("\n5️⃣ Testing Location Statistics...")
        try:
            response = await client.get("http://localhost:8081/location/test_location/stats")
            if response.status_code == 200:
                stats = response.json()
                print(f"✅ Location stats working - Active calls: {stats.get('active_calls', 0)}")
            else:
                print(f"❌ Location stats error: {response.status_code}")
        except Exception as e:
            print(f"❌ Location stats failed: {e}")
    
    print("\n" + "="*50)
    print("🎯 System Test Complete!")
    print("\n📋 Demo URLs:")
    print("   Main Demo: http://localhost:8081/demo")
    print("   Staff Dashboard: http://localhost:8081/staff/dashboard")
    print("   Customer Demo: http://localhost:8081/demo/customer")
    print("="*50)

if __name__ == "__main__":
    asyncio.run(test_system_components())