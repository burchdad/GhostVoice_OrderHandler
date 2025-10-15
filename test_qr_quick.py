"""
Quick test of the QR generation API
"""
import asyncio
import httpx

async def test_qr_generation():
    """Test QR code generation"""
    
    print("🧪 Testing QR Generation API...")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post("http://localhost:8081/qr/generate", json={
                "location_id": "demo_store_001",
                "station_type": "register",
                "station_id": "reg_demo_01"
            })
            
            if response.status_code == 200:
                data = response.json()
                print("✅ QR Generation successful!")
                print(f"   QR ID: {data['qr_id']}")
                print(f"   Order URL: {data['order_url']}")
                print(f"   Display URL: {data['display_url']}")
                return True
            else:
                print(f"❌ QR Generation failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Test failed: {e}")
            return False

if __name__ == "__main__":
    asyncio.run(test_qr_generation())