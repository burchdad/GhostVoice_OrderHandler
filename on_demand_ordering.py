"""
On-Demand Voice Ordering System
QR Code triggered phone calls for restaurant ordering when staff unavailable
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import uuid
import qrcode
import io
import base64
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse
import httpx

from order_management import DriveThruOrderManager
from restaurant_monitoring import RealTimeMonitor

logger = logging.getLogger(__name__)

# ================================
# ON-DEMAND ORDERING MODELS
# ================================

class OrderTriggerType(Enum):
    QR_CODE = "qr_code"
    BUTTON_PRESS = "button_press"
    KIOSK_FALLBACK = "kiosk_fallback"
    ACCESSIBILITY = "accessibility_request"

class CallStatus(Enum):
    REQUESTED = "requested"
    CALLING = "calling"
    CONNECTED = "connected"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ABANDONED = "abandoned"

@dataclass
class OnDemandOrderRequest:
    """Request for on-demand voice ordering"""
    request_id: str
    trigger_type: OrderTriggerType
    customer_phone: str
    location_id: str
    table_number: Optional[str] = None
    kiosk_id: Optional[str] = None
    accessibility_needs: List[str] = field(default_factory=list)
    preferred_language: str = "en"
    created_at: datetime = field(default_factory=datetime.now)
    
    # Call tracking
    call_status: CallStatus = CallStatus.REQUESTED
    call_sid: Optional[str] = None
    estimated_call_time: Optional[datetime] = None
    actual_call_time: Optional[datetime] = None
    order_session_id: Optional[str] = None

@dataclass
class QRCodeSession:
    """QR code session for ordering"""
    qr_id: str
    location_id: str
    station_type: str  # "register", "kiosk", "table"
    station_id: str
    active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(default_factory=lambda: datetime.now() + timedelta(hours=24))
    usage_count: int = 0
    max_uses: Optional[int] = None

# ================================
# ON-DEMAND ORDERING MANAGER
# ================================

class OnDemandOrderingManager:
    """Manages QR code triggered voice ordering"""
    
    def __init__(self, twilio_client=None, base_url: str = "http://localhost:8000"):
        self.twilio_client = twilio_client
        self.base_url = base_url
        self.active_requests: Dict[str, OnDemandOrderRequest] = {}
        self.qr_sessions: Dict[str, QRCodeSession] = {}
        self.order_manager: Optional[DriveThruOrderManager] = None
        self.monitor: Optional[RealTimeMonitor] = None
        
        # Configuration
        self.default_call_timeout = 300  # 5 minutes
        self.queue_size_limit = 10  # Max simultaneous calls
        self.estimated_wait_time = 30  # seconds
        
    def set_dependencies(self, order_manager: DriveThruOrderManager, monitor: RealTimeMonitor):
        """Set dependencies after initialization"""
        self.order_manager = order_manager
        self.monitor = monitor
    
    def generate_qr_code(self, location_id: str, station_type: str, station_id: str) -> Tuple[str, str]:
        """Generate QR code for on-demand ordering"""
        
        qr_id = f"qr_{location_id}_{station_type}_{station_id}_{int(datetime.now().timestamp())}"
        
        # Create QR session
        qr_session = QRCodeSession(
            qr_id=qr_id,
            location_id=location_id,
            station_type=station_type,
            station_id=station_id
        )
        
        self.qr_sessions[qr_id] = qr_session
        
        # Generate QR code URL
        order_url = f"{self.base_url}/order/voice-request?qr_id={qr_id}"
        
        # Create QR code image
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(order_url)
        qr.make(fit=True)
        
        # Convert to base64 for easy embedding
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        logger.info(f"Generated QR code {qr_id} for {station_type} {station_id} at location {location_id}")
        
        return qr_id, qr_code_base64
    
    async def request_voice_call(self, qr_id: str, customer_phone: str, 
                               accessibility_needs: List[str] = None) -> Dict[str, Any]:
        """Process request for voice ordering call"""
        
        # Validate QR code
        if qr_id not in self.qr_sessions:
            raise HTTPException(status_code=404, detail="Invalid QR code")
        
        qr_session = self.qr_sessions[qr_id]
        
        if not qr_session.active:
            raise HTTPException(status_code=410, detail="QR code has expired")
        
        if qr_session.max_uses and qr_session.usage_count >= qr_session.max_uses:
            raise HTTPException(status_code=429, detail="QR code usage limit exceeded")
        
        # Check queue capacity
        active_calls = len([req for req in self.active_requests.values() 
                           if req.call_status in [CallStatus.CALLING, CallStatus.CONNECTED, CallStatus.IN_PROGRESS]])
        
        if active_calls >= self.queue_size_limit:
            return {
                "status": "queue_full",
                "message": "All voice assistants are busy. Please try again in a few minutes.",
                "estimated_wait": "3-5 minutes",
                "alternatives": [
                    "Use the digital kiosk",
                    "Wait for staff assistance",
                    "Try again in a few minutes"
                ]
            }
        
        # Create order request
        request_id = str(uuid.uuid4())
        
        order_request = OnDemandOrderRequest(
            request_id=request_id,
            trigger_type=OrderTriggerType.QR_CODE,
            customer_phone=customer_phone,
            location_id=qr_session.location_id,
            table_number=qr_session.station_id if qr_session.station_type == "table" else None,
            kiosk_id=qr_session.station_id if qr_session.station_type == "kiosk" else None,
            accessibility_needs=accessibility_needs or [],
            estimated_call_time=datetime.now() + timedelta(seconds=self.estimated_wait_time)
        )
        
        self.active_requests[request_id] = order_request
        qr_session.usage_count += 1
        
        # Initiate call
        call_result = await self._initiate_voice_call(order_request)
        
        logger.info(f"Voice order requested via QR {qr_id} for phone {customer_phone}")
        
        return {
            "status": "call_initiated",
            "request_id": request_id,
            "estimated_call_time": order_request.estimated_call_time.isoformat(),
            "message": "Your voice ordering call will begin shortly. Please answer your phone!",
            "call_details": call_result
        }
    
    async def _initiate_voice_call(self, order_request: OnDemandOrderRequest) -> Dict[str, Any]:
        """Initiate the actual voice call using Twilio or similar"""
        
        try:
            order_request.call_status = CallStatus.CALLING
            
            if self.twilio_client:
                # Real Twilio integration
                call = self.twilio_client.calls.create(
                    to=order_request.customer_phone,
                    from_='+1234567890',  # Your Twilio number
                    url=f"{self.base_url}/webhooks/voice_order/{order_request.request_id}",
                    timeout=20,
                    record=True
                )
                
                order_request.call_sid = call.sid
                
                return {
                    "call_sid": call.sid,
                    "status": "calling",
                    "message": "Calling your phone now..."
                }
            else:
                # Mock call for demo
                await asyncio.sleep(2)  # Simulate call setup time
                order_request.call_status = CallStatus.CONNECTED
                order_request.actual_call_time = datetime.now()
                
                # Start order session
                if self.order_manager:
                    session_id = f"voice_order_{order_request.request_id}"
                    order_request.order_session_id = session_id
                    
                    await self.order_manager.start_order(
                        session_id, 
                        f"location_{order_request.location_id}",
                        order_request.customer_phone
                    )
                
                return {
                    "call_sid": f"mock_call_{order_request.request_id}",
                    "status": "connected",
                    "message": "Call connected successfully (demo mode)"
                }
                
        except Exception as e:
            logger.error(f"Failed to initiate call: {e}")
            order_request.call_status = CallStatus.FAILED
            
            return {
                "status": "failed",
                "error": str(e),
                "message": "Failed to place call. Please try again or use alternative ordering method."
            }
    
    async def handle_voice_webhook(self, request_id: str) -> str:
        """Handle Twilio voice webhook for order calls"""
        
        if request_id not in self.active_requests:
            return """<?xml version="1.0" encoding="UTF-8"?>
                     <Response>
                         <Say>Sorry, this ordering session is no longer valid.</Say>
                         <Hangup/>
                     </Response>"""
        
        order_request = self.active_requests[request_id]
        order_request.call_status = CallStatus.CONNECTED
        order_request.actual_call_time = datetime.now()
        
        # Generate TwiML for voice ordering
        twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
        <Response>
            <Say voice="alice">
                Hi! Thanks for choosing voice ordering. I'm your AI assistant and I'm ready to take your order. 
                What can I get started for you today?
            </Say>
            <Gather input="speech" timeout="10" action="{self.base_url}/webhooks/voice_order/{request_id}/process">
                <Say>I'm listening for your order...</Say>
            </Gather>
            <Say>I didn't hear anything. Let me try again.</Say>
            <Redirect>{self.base_url}/webhooks/voice_order/{request_id}</Redirect>
        </Response>"""
        
        return twiml
    
    async def process_voice_input(self, request_id: str, speech_result: str, confidence: float) -> str:
        """Process speech input during voice ordering call"""
        
        if request_id not in self.active_requests:
            return """<?xml version="1.0" encoding="UTF-8"?>
                     <Response><Say>Order session expired.</Say><Hangup/></Response>"""
        
        order_request = self.active_requests[request_id]
        order_request.call_status = CallStatus.IN_PROGRESS
        
        # Process with order manager
        if self.order_manager and order_request.order_session_id:
            try:
                response, metadata = await self.order_manager.process_customer_input(
                    order_request.order_session_id,
                    speech_result,
                    confidence
                )
                
                # Check if order is complete
                if metadata.get("action") == "complete":
                    order_request.call_status = CallStatus.COMPLETED
                    
                    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
                    <Response>
                        <Say voice="alice">{response}</Say>
                        <Say voice="alice">Your order is complete! You can pick it up at the counter when ready. Thanks for using voice ordering!</Say>
                        <Hangup/>
                    </Response>"""
                    
                else:
                    # Continue conversation
                    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
                    <Response>
                        <Say voice="alice">{response}</Say>
                        <Gather input="speech" timeout="10" action="{self.base_url}/webhooks/voice_order/{request_id}/process">
                            <Say>What else can I get for you?</Say>
                        </Gather>
                        <Say>I didn't catch that. Let me transfer you to a team member.</Say>
                        <Hangup/>
                    </Response>"""
                
                return twiml
                
            except Exception as e:
                logger.error(f"Error processing voice input: {e}")
                
                return f"""<?xml version="1.0" encoding="UTF-8"?>
                <Response>
                    <Say voice="alice">I'm having trouble processing your order. Let me get a team member to help you.</Say>
                    <Hangup/>
                </Response>"""
    
    def get_qr_code_html(self, qr_id: str) -> str:
        """Generate HTML page for QR code display"""
        
        if qr_id not in self.qr_sessions:
            return "<h1>Invalid QR Code</h1>"
        
        qr_session = self.qr_sessions[qr_id]
        order_url = f"{self.base_url}/order/voice-request?qr_id={qr_id}"
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Voice Ordering - Scan to Order</title>
            <style>
                body {{ font-family: Arial, sans-serif; text-align: center; padding: 20px; background: #f5f5f5; }}
                .qr-container {{ background: white; border-radius: 15px; padding: 40px; margin: 20px auto; max-width: 400px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }}
                .qr-code {{ margin: 20px 0; }}
                .instructions {{ font-size: 18px; margin: 20px 0; line-height: 1.5; }}
                .phone-input {{ font-size: 16px; padding: 10px; margin: 10px; border: 2px solid #ddd; border-radius: 5px; }}
                .order-button {{ background: #4CAF50; color: white; padding: 15px 30px; font-size: 18px; border: none; border-radius: 5px; cursor: pointer; }}
                .order-button:hover {{ background: #45a049; }}
                .features {{ text-align: left; margin: 20px 0; }}
                .feature {{ margin: 10px 0; }}
            </style>
        </head>
        <body>
            <div class="qr-container">
                <h1>🎤 Voice Ordering Available</h1>
                <p class="instructions">
                    Skip the wait! Get personalized AI assistance with your order.
                </p>
                
                <div class="features">
                    <div class="feature">✅ <strong>No waiting</strong> for staff</div>
                    <div class="feature">✅ <strong>Easy ordering</strong> by voice</div>
                    <div class="feature">✅ <strong>Accessible</strong> for all customers</div>
                    <div class="feature">✅ <strong>Fast and accurate</strong> order taking</div>
                </div>
                
                <div style="border-top: 1px solid #eee; padding-top: 20px; margin-top: 20px;">
                    <h3>Enter your phone number to start:</h3>
                    <input type="tel" id="phoneNumber" placeholder="(555) 123-4567" class="phone-input">
                    <br>
                    <button onclick="requestVoiceCall()" class="order-button">📞 Call Me to Order</button>
                </div>
                
                <p style="font-size: 14px; color: #666; margin-top: 20px;">
                    Or scan this QR code with your phone camera
                </p>
                <div style="font-family: monospace; font-size: 12px; background: #f0f0f0; padding: 10px; border-radius: 5px;">
                    {order_url}
                </div>
            </div>
            
            <script>
                function requestVoiceCall() {{
                    const phone = document.getElementById('phoneNumber').value;
                    if (!phone) {{
                        alert('Please enter your phone number');
                        return;
                    }}
                    
                    fetch('/order/voice-request', {{
                        method: 'POST',
                        headers: {{ 'Content-Type': 'application/json' }},
                        body: JSON.stringify({{
                            qr_id: '{qr_id}',
                            customer_phone: phone
                        }})
                    }})
                    .then(response => response.json())
                    .then(data => {{
                        if (data.status === 'call_initiated') {{
                            alert('Great! We\\'re calling you now. Please answer your phone to place your order!');
                        }} else if (data.status === 'queue_full') {{
                            alert('All voice assistants are busy. ' + data.message);
                        }} else {{
                            alert('Error: ' + data.message);
                        }}
                    }})
                    .catch(error => alert('Error requesting call: ' + error));
                }}
            </script>
        </body>
        </html>
        """
        
        return html
    
    def get_request_status(self, request_id: str) -> Optional[Dict[str, Any]]:
        """Get status of an ordering request"""
        
        if request_id not in self.active_requests:
            return None
        
        order_request = self.active_requests[request_id]
        
        return {
            "request_id": request_id,
            "status": order_request.call_status.value,
            "customer_phone": order_request.customer_phone,
            "location_id": order_request.location_id,
            "created_at": order_request.created_at.isoformat(),
            "estimated_call_time": order_request.estimated_call_time.isoformat() if order_request.estimated_call_time else None,
            "actual_call_time": order_request.actual_call_time.isoformat() if order_request.actual_call_time else None,
            "order_session_id": order_request.order_session_id
        }
    
    def get_location_stats(self, location_id: str) -> Dict[str, Any]:
        """Get statistics for a location"""
        
        location_requests = [req for req in self.active_requests.values() 
                           if req.location_id == location_id]
        
        active_calls = len([req for req in location_requests 
                          if req.call_status in [CallStatus.CALLING, CallStatus.CONNECTED, CallStatus.IN_PROGRESS]])
        
        completed_today = len([req for req in location_requests 
                             if req.call_status == CallStatus.COMPLETED 
                             and req.created_at.date() == datetime.now().date()])
        
        return {
            "location_id": location_id,
            "active_calls": active_calls,
            "queue_capacity": self.queue_size_limit - active_calls,
            "completed_orders_today": completed_today,
            "average_wait_time": self.estimated_wait_time,
            "qr_codes_active": len([qr for qr in self.qr_sessions.values() 
                                  if qr.location_id == location_id and qr.active])
        }

# ================================
# TESTING
# ================================

async def test_on_demand_ordering():
    """Test the on-demand ordering system"""
    print("=== On-Demand Voice Ordering Test ===")
    
    # Create manager
    manager = OnDemandOrderingManager()
    
    # Generate QR code
    qr_id, qr_code_base64 = manager.generate_qr_code("loc_001", "register", "reg_01")
    print(f"Generated QR code: {qr_id}")
    
    # Simulate order request
    result = await manager.request_voice_call(qr_id, "+1234567890")
    print(f"Order request result: {result}")
    
    # Check status
    status = manager.get_request_status(result.get("request_id"))
    print(f"Request status: {status}")
    
    # Get location stats
    stats = manager.get_location_stats("loc_001")
    print(f"Location stats: {stats}")

if __name__ == "__main__":
    asyncio.run(test_on_demand_ordering())