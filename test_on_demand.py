"""
Test script for On-Demand Voice Ordering system
Tests QR code generation and voice ordering workflow
"""

import asyncio
import json
import time
from datetime import datetime
import httpx

async def test_on_demand_ordering():
    """Test the complete on-demand ordering workflow"""
    
    base_url = "http://localhost:8000"
    client = httpx.AsyncClient()
    
    print("=" * 60)
    print("🎤 TESTING ON-DEMAND VOICE ORDERING SYSTEM")
    print("=" * 60)
    
    try:
        # Test 1: Generate QR Code
        print("\n1️⃣ Testing QR Code Generation...")
        
        qr_response = await client.post(f"{base_url}/qr/generate", json={
            "location_id": "test_location_001",
            "station_type": "register",
            "station_id": "reg_test_01"
        })
        
        if qr_response.status_code == 200:
            qr_data = qr_response.json()
            print(f"✅ QR Code generated successfully!")
            print(f"   QR ID: {qr_data['qr_id']}")
            print(f"   Order URL: {qr_data['order_url']}")
            print(f"   Display URL: {qr_data['display_url']}")
        else:
            print(f"❌ QR Code generation failed: {qr_response.text}")
            return
        
        # Test 2: Request Voice Call
        print("\n2️⃣ Testing Voice Call Request...")
        
        call_response = await client.post(f"{base_url}/order/voice-request", json={
            "qr_id": qr_data["qr_id"],
            "customer_phone": "+1234567890",
            "accessibility_needs": []
        })
        
        if call_response.status_code == 200:
            call_data = call_response.json()
            print(f"✅ Voice call requested successfully!")
            print(f"   Status: {call_data['status']}")
            print(f"   Request ID: {call_data['request_id']}")
            print(f"   Message: {call_data['message']}")
            
            request_id = call_data["request_id"]
        else:
            print(f"❌ Voice call request failed: {call_response.text}")
            return
        
        # Test 3: Check Request Status
        print("\n3️⃣ Testing Request Status...")
        
        await asyncio.sleep(1)  # Give time for processing
        
        status_response = await client.get(f"{base_url}/order/status/{request_id}")
        
        if status_response.status_code == 200:
            status_data = status_response.json()
            print(f"✅ Status retrieved successfully!")
            print(f"   Request ID: {status_data['request_id']}")
            print(f"   Status: {status_data['status']}")
            print(f"   Customer Phone: {status_data['customer_phone']}")
            print(f"   Location: {status_data['location_id']}")
            print(f"   Created: {status_data['created_at']}")
        else:
            print(f"❌ Status check failed: {status_response.text}")
        
        # Test 4: Check Location Stats
        print("\n4️⃣ Testing Location Statistics...")
        
        stats_response = await client.get(f"{base_url}/location/test_location_001/stats")
        
        if stats_response.status_code == 200:
            stats_data = stats_response.json()
            print(f"✅ Location stats retrieved successfully!")
            print(f"   Location ID: {stats_data['location_id']}")
            print(f"   Active Calls: {stats_data['active_calls']}")
            print(f"   Queue Capacity: {stats_data['queue_capacity']}")
            print(f"   Completed Today: {stats_data['completed_orders_today']}")
            print(f"   Average Wait: {stats_data['average_wait_time']}s")
            print(f"   Active QR Codes: {stats_data['qr_codes_active']}")
        else:
            print(f"❌ Location stats failed: {stats_response.text}")
        
        # Test 5: Test Multiple QR Codes
        print("\n5️⃣ Testing Multiple QR Code Generation...")
        
        stations = [
            ("register", "reg_01"),
            ("kiosk", "kiosk_01"),
            ("table", "table_05"),
            ("counter", "counter_01")
        ]
        
        for station_type, station_id in stations:
            response = await client.post(f"{base_url}/qr/generate", json={
                "location_id": "test_location_001",
                "station_type": station_type,
                "station_id": station_id
            })
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Generated QR for {station_type} {station_id}: {data['qr_id']}")
            else:
                print(f"❌ Failed to generate QR for {station_type} {station_id}")
        
        # Test 6: Test Queue Full Scenario
        print("\n6️⃣ Testing Queue Full Scenario...")
        
        # Make multiple rapid requests to test queue limits
        request_ids = []
        for i in range(12):  # More than queue limit
            response = await client.post(f"{base_url}/order/voice-request", json={
                "qr_id": qr_data["qr_id"],
                "customer_phone": f"+123456789{i}",
                "accessibility_needs": []
            })
            
            if response.status_code == 200:
                data = response.json()
                if data["status"] == "queue_full":
                    print(f"✅ Queue full detected at request {i+1}")
                    print(f"   Message: {data['message']}")
                    break
                else:
                    request_ids.append(data["request_id"])
            else:
                print(f"❌ Request {i+1} failed: {response.text}")
        
        print(f"\n📊 Successfully processed {len(request_ids)} requests before queue full")
        
        # Final stats
        final_stats_response = await client.get(f"{base_url}/location/test_location_001/stats")
        if final_stats_response.status_code == 200:
            final_stats = final_stats_response.json()
            print(f"\n📈 Final Location Stats:")
            print(f"   Active Calls: {final_stats['active_calls']}")
            print(f"   Queue Capacity Remaining: {final_stats['queue_capacity']}")
            print(f"   Total QR Codes: {final_stats['qr_codes_active']}")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
    
    finally:
        await client.aclose()
    
    print("\n" + "=" * 60)
    print("🏁 ON-DEMAND ORDERING TESTS COMPLETED")
    print("=" * 60)

async def test_ui_endpoints():
    """Test the user interface endpoints"""
    
    base_url = "http://localhost:8000"
    client = httpx.AsyncClient()
    
    print("\n🖥️ Testing UI Endpoints...")
    
    endpoints = [
        ("/staff/dashboard", "Staff Dashboard"),
        ("/demo/customer", "Customer Demo"),
        ("/demo", "Main Demo")
    ]
    
    for endpoint, name in endpoints:
        try:
            response = await client.get(f"{base_url}{endpoint}")
            if response.status_code == 200:
                print(f"✅ {name} accessible at {endpoint}")
            else:
                print(f"❌ {name} failed: {response.status_code}")
        except Exception as e:
            print(f"❌ {name} error: {e}")
    
    await client.aclose()

if __name__ == "__main__":
    print("Starting On-Demand Voice Ordering Tests...")
    print("Make sure the server is running on http://localhost:8000")
    print()
    
    # Run tests
    asyncio.run(test_on_demand_ordering())
    asyncio.run(test_ui_endpoints())
    
    print("\n🎯 Manual Testing Instructions:")
    print("1. Visit http://localhost:8000/staff/dashboard to generate QR codes")
    print("2. Visit http://localhost:8000/demo/customer to see customer experience")
    print("3. Scan generated QR codes with your phone to test the mobile flow")
    print("4. Enter a phone number and test the voice ordering workflow")
    print("\n💡 Integration with Real Services:")
    print("- Set up Twilio account and add credentials for real phone calls")
    print("- Configure real voice AI providers (OpenAI, ElevenLabs)")
    print("- Connect to actual POS systems for order fulfillment")