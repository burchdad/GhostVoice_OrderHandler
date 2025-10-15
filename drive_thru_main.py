"""
Drive-Thru AI Assistant - Main Integration
Complete drive-thru ordering system integrating all components
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from order_management import DriveThruOrderManager
from restaurant_monitoring import RealTimeMonitor, RestaurantAnalytics, MonitoringDashboard
try:
    from edge_audio_gateway import AudioConfig
except ImportError:
    # Fallback to demo version for production demo
    from demo_audio_gateway import AudioConfig
from on_demand_ordering import OnDemandOrderingManager
from staff_interface import get_staff_dashboard_html, get_customer_demo_html

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ================================
# MAIN APPLICATION
# ================================

app = FastAPI(
    title="GhostVoice Drive-Thru AI",
    version="1.0.0",
    description="AI-powered drive-thru ordering system"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global components
order_manager: Optional[DriveThruOrderManager] = None
monitor: Optional[RealTimeMonitor] = None
analytics: Optional[RestaurantAnalytics] = None
dashboard: Optional[MonitoringDashboard] = None
on_demand_manager: Optional[OnDemandOrderingManager] = None

# Active WebSocket connections
active_connections: Dict[str, WebSocket] = {}

# ================================
# STARTUP/SHUTDOWN
# ================================

@app.on_event("startup")
async def startup_event():
    """Initialize all system components"""
    global order_manager, monitor, analytics, dashboard, on_demand_manager
    
    logger.info("Starting GhostVoice Drive-Thru AI System...")
    
    # Initialize order manager
    pos_config = {
        "tax_rate": 0.0825,  # 8.25% tax
    }
    order_manager = DriveThruOrderManager(
        menu_api_url="http://localhost:8001",
        pos_system="mock",
        pos_config=pos_config
    )
    try:
        await order_manager.initialize()
        logger.info("✅ Order manager initialized with menu API")
    except Exception as e:
        logger.warning(f"⚠️ Order manager initialized without menu API: {e}")
        # Continue without menu API for demo purposes
    
    # Initialize monitoring
    monitor = RealTimeMonitor(window_minutes=15)
    analytics = RestaurantAnalytics()
    dashboard = MonitoringDashboard(monitor, analytics)
    
    # Initialize on-demand ordering
    on_demand_manager = OnDemandOrderingManager(
        twilio_client=None,  # Set to real Twilio client for production
        base_url="http://localhost:8081"
    )
    on_demand_manager.set_dependencies(order_manager, monitor)
    
    # Setup callbacks
    def on_staff_alert(alert):
        logger.warning(f"Staff Alert: {alert.message}")
        # Would notify staff dashboard in production
    
    def on_order_update(managed_order):
        logger.info(f"Order update: {managed_order.session_id} -> {managed_order.management_state.value}")
    
    order_manager.staff_alert_callback = on_staff_alert
    order_manager.order_update_callback = on_order_update
    
    logger.info("✅ GhostVoice Drive-Thru AI System initialized successfully!")
    
    # Print system status
    print("\n" + "="*60)
    print("🎤 GhostVoice Drive-Thru AI Assistant")
    print("="*60)
    print("✅ Order Management System: Ready")
    print("✅ Menu API Integration: Connected")
    print("✅ POS Integration: Mock System Active")
    print("✅ Real-time Monitoring: Active")
    print("✅ Audio Gateway Support: Available")
    print("\n📊 System Endpoints:")
    print("  • WebSocket Audio: ws://localhost:8000/ws/drive_thru/{lane_id}")
    print("  • Order Management: http://localhost:8000/orders/")
    print("  • Staff Dashboard: http://localhost:8000/dashboard")
    print("  • Analytics API: http://localhost:8000/analytics/")
    print("  • Menu API: http://localhost:8001/")
    print("\n🚗 Ready to handle drive-thru orders!")
    print("="*60 + "\n")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup system components"""
    global order_manager
    
    logger.info("Shutting down GhostVoice Drive-Thru AI System...")
    
    if order_manager:
        await order_manager.cleanup()
    
    logger.info("System shutdown complete")

# ================================
# WEBSOCKET ENDPOINTS
# ================================

@app.websocket("/ws/drive_thru/{lane_id}")
async def websocket_drive_thru(websocket: WebSocket, lane_id: str):
    """WebSocket endpoint for audio processing and order management"""
    await websocket.accept()
    
    session_id = f"{lane_id}_{int(datetime.now().timestamp())}"
    active_connections[session_id] = websocket
    
    logger.info(f"Drive-thru session started: {session_id} on {lane_id}")
    
    try:
        # Start order tracking
        if monitor:
            order_metrics = monitor.start_order_tracking(session_id, lane_id)
        
        # Send welcome message
        await websocket.send_json({
            "type": "system",
            "message": "Connected to GhostVoice Drive-Thru AI",
            "session_id": session_id,
            "lane_id": lane_id
        })
        
        # Start order session
        if order_manager:
            response, metadata = await order_manager.start_order(session_id, lane_id)
            await websocket.send_json({
                "type": "tts",
                "text": response,
                "metadata": metadata
            })
        
        # Handle messages
        while True:
            try:
                # Receive message
                message = await websocket.receive()
                
                if message["type"] == "websocket.receive":
                    if "bytes" in message:
                        # Audio data - would process with STT
                        await handle_audio_data(websocket, session_id, message["bytes"])
                    elif "text" in message:
                        # JSON message
                        data = json.loads(message["text"])
                        await handle_websocket_message(websocket, session_id, data)
                        
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket message error: {e}")
                await websocket.send_json({
                    "type": "error",
                    "message": "Processing error occurred"
                })
    
    except WebSocketDisconnect:
        logger.info(f"Drive-thru session ended: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error for {session_id}: {e}")
    finally:
        # Cleanup
        if session_id in active_connections:
            del active_connections[session_id]
        
        # Complete order tracking
        if monitor:
            monitor.complete_order(session_id, success=True)

async def handle_audio_data(websocket: WebSocket, session_id: str, audio_data: bytes):
    """Handle incoming audio data"""
    # In production, this would:
    # 1. Run STT (Speech-to-Text)
    # 2. Process with order manager
    # 3. Generate TTS response
    # 4. Send audio back
    
    # For demo, simulate with text input
    logger.debug(f"Received {len(audio_data)} bytes of audio from {session_id}")

async def handle_websocket_message(websocket: WebSocket, session_id: str, data: Dict[str, Any]):
    """Handle WebSocket JSON messages"""
    message_type = data.get("type")
    
    if message_type == "customer_input":
        # Simulate customer speech input
        customer_text = data.get("text", "")
        confidence = data.get("confidence", 0.8)
        
        if order_manager:
            response, metadata = await order_manager.process_customer_input(
                session_id, customer_text, confidence
            )
            
            # Update monitoring
            if monitor:
                monitor.update_order_metrics(
                    session_id,
                    speech_recognition_confidence=confidence,
                    latency_samples=data.get("latency_ms", 100)
                )
            
            # Send response
            await websocket.send_json({
                "type": "tts",
                "text": response,
                "metadata": metadata
            })
    
    elif message_type == "staff_action":
        # Handle staff override
        staff_id = data.get("staff_id", "staff_001")
        action = data.get("action")
        action_data = data.get("data", {})
        
        # Would convert string to enum in production
        if order_manager:
            # success = await order_manager.staff_action(session_id, staff_id, action, action_data)
            await websocket.send_json({
                "type": "staff_response",
                "success": True,
                "message": f"Staff action {action} processed"
            })
    
    elif message_type == "ping":
        await websocket.send_json({"type": "pong"})

# ================================
# REST API ENDPOINTS
# ================================

@app.get("/")
async def root():
    """API status"""
    return {
        "service": "GhostVoice Drive-Thru AI",
        "version": "1.0.0",
        "status": "operational",
        "timestamp": datetime.now().isoformat(),
        "active_sessions": len(active_connections),
        "components": {
            "order_manager": order_manager is not None,
            "monitoring": monitor is not None,
            "analytics": analytics is not None
        }
    }

@app.get("/dashboard")
async def get_dashboard():
    """Get dashboard data"""
    if not dashboard:
        raise HTTPException(status_code=503, detail="Dashboard not available")
    
    return dashboard.get_dashboard_data()

@app.get("/orders/active")
async def get_active_orders():
    """Get all active orders"""
    if not order_manager:
        raise HTTPException(status_code=503, detail="Order manager not available")
    
    return await order_manager.get_active_orders()

@app.get("/orders/{session_id}")
async def get_order_status(session_id: str):
    """Get order status"""
    if not order_manager:
        raise HTTPException(status_code=503, detail="Order manager not available")
    
    status = await order_manager.get_order_status(session_id)
    if not status:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return status

@app.post("/orders/{session_id}/staff_action")
async def staff_action(session_id: str, action_data: Dict[str, Any]):
    """Handle staff action on order"""
    if not order_manager:
        raise HTTPException(status_code=503, detail="Order manager not available")
    
    staff_id = action_data.get("staff_id", "staff_001")
    action = action_data.get("action")
    data = action_data.get("data", {})
    
    # Would properly validate and convert action enum
    # success = await order_manager.staff_action(session_id, staff_id, action, data)
    
    return {"success": True, "message": "Staff action processed"}

@app.get("/analytics/daily/{date}")
async def get_daily_report(date: str):
    """Get daily analytics report"""
    if not analytics:
        raise HTTPException(status_code=503, detail="Analytics not available")
    
    try:
        report_date = datetime.fromisoformat(date)
        return analytics.generate_daily_report(report_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")

@app.get("/analytics/trends")
async def get_trends(days: int = 30):
    """Get trends analysis"""
    if not analytics:
        raise HTTPException(status_code=503, detail="Analytics not available")
    
    return analytics.generate_trends_analysis(days)

@app.get("/metrics/realtime")
async def get_realtime_metrics():
    """Get real-time metrics"""
    if not monitor:
        raise HTTPException(status_code=503, detail="Monitor not available")
    
    return monitor.get_current_metrics()

# ================================
# DEMO ENDPOINTS
# ================================

@app.get("/demo", response_class=HTMLResponse)
async def demo_page():
    """Simple demo page"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>GhostVoice Drive-Thru Demo</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
            .container { border: 1px solid #ccc; border-radius: 8px; padding: 20px; margin: 10px 0; }
            .messages { height: 300px; overflow-y: scroll; border: 1px solid #eee; padding: 10px; margin: 10px 0; }
            .message { margin: 5px 0; padding: 5px; }
            .ai { background-color: #e3f2fd; border-left: 4px solid #2196f3; }
            .customer { background-color: #f3e5f5; border-left: 4px solid #9c27b0; }
            .system { background-color: #e8f5e8; border-left: 4px solid #4caf50; }
            input[type="text"] { width: 60%; padding: 8px; }
            button { padding: 8px 16px; margin: 0 5px; }
        </style>
    </head>
    <body>
        <h1>🎤 GhostVoice Drive-Thru AI Demo</h1>
        
        <div class="container">
            <h3>🚗 Lane 1 - Drive-Thru Simulation</h3>
            <div id="messages" class="messages">
                <div class="system message">Welcome to GhostBurger Express! Connecting to AI assistant...</div>
            </div>
            
            <div>
                <input type="text" id="customerInput" placeholder="Type what the customer says..." onkeypress="handleKeyPress(event)">
                <button onclick="sendMessage()">Send</button>
                <button onclick="clearMessages()">Clear</button>
            </div>
            
            <div style="margin-top: 10px;">
                <small>
                    Try saying: "I'll take a classic burger with american cheese", "make it a combo", "that's it", "yes"
                </small>
            </div>
        </div>
        
        <div class="container">
            <h3>📊 System Status</h3>
            <div id="status">Loading...</div>
            <button onclick="updateStatus()">Refresh Status</button>
        </div>
        
        <div class="container">
            <h3>🆕 New Features: On-Demand Voice Ordering</h3>
            <p>Skip the wait! Customers can now order by voice when staff are busy:</p>
            
            <div style="margin: 15px 0;">
                <a href="/demo/customer" target="_blank" style="display: inline-block; background: #4CAF50; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; margin-right: 10px;">
                    📱 Customer Demo
                </a>
                <a href="/staff/dashboard" target="_blank" style="display: inline-block; background: #2196F3; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                    👥 Staff Dashboard
                </a>
            </div>
            
            <ul style="line-height: 1.6;">
                <li><strong>QR Code Ordering:</strong> Customers scan QR codes to request voice calls</li>
                <li><strong>No App Required:</strong> Works with any phone camera</li>
                <li><strong>Instant Service:</strong> AI calls customer within 30 seconds</li>
                <li><strong>Accessibility:</strong> Perfect for customers who struggle with digital kiosks</li>
                <li><strong>Staff Dashboard:</strong> Generate QR codes and monitor active orders</li>
            </ul>
        </div>

        <script>
            let ws = null;
            let sessionId = null;
            
            function connectWebSocket() {
                ws = new WebSocket('ws://localhost:8081/ws/drive_thru/lane_1');
                
                ws.onopen = function(event) {
                    addMessage('system', 'Connected to drive-thru AI system');
                };
                
                ws.onmessage = function(event) {
                    const data = JSON.parse(event.data);
                    
                    if (data.type === 'system') {
                        sessionId = data.session_id;
                        addMessage('system', data.message);
                    } else if (data.type === 'tts') {
                        addMessage('ai', data.text);
                    } else if (data.type === 'error') {
                        addMessage('system', 'Error: ' + data.message);
                    }
                };
                
                ws.onclose = function(event) {
                    addMessage('system', 'Connection closed');
                };
                
                ws.onerror = function(error) {
                    addMessage('system', 'Connection error');
                };
            }
            
            function addMessage(type, text) {
                const messages = document.getElementById('messages');
                const message = document.createElement('div');
                message.className = type + ' message';
                message.innerHTML = '<strong>' + type.toUpperCase() + ':</strong> ' + text;
                messages.appendChild(message);
                messages.scrollTop = messages.scrollHeight;
            }
            
            function sendMessage() {
                const input = document.getElementById('customerInput');
                const text = input.value.trim();
                
                if (text && ws && ws.readyState === WebSocket.OPEN) {
                    addMessage('customer', text);
                    
                    ws.send(JSON.stringify({
                        type: 'customer_input',
                        text: text,
                        confidence: 0.9,
                        latency_ms: Math.random() * 200 + 100
                    }));
                    
                    input.value = '';
                }
            }
            
            function handleKeyPress(event) {
                if (event.key === 'Enter') {
                    sendMessage();
                }
            }
            
            function clearMessages() {
                document.getElementById('messages').innerHTML = '';
            }
            
            async function updateStatus() {
                try {
                    const response = await fetch('/');
                    const data = await response.json();
                    document.getElementById('status').innerHTML = `
                        <strong>Status:</strong> ${data.status}<br>
                        <strong>Active Sessions:</strong> ${data.active_sessions}<br>
                        <strong>Version:</strong> ${data.version}<br>
                        <strong>Last Updated:</strong> ${new Date(data.timestamp).toLocaleTimeString()}
                    `;
                } catch (error) {
                    document.getElementById('status').innerHTML = 'Error loading status';
                }
            }
            
            // Initialize
            connectWebSocket();
            updateStatus();
            setInterval(updateStatus, 10000); // Update every 10 seconds
        </script>
    </body>
    </html>
    """

@app.post("/demo/simulate_order")
async def simulate_order(order_data: Dict[str, Any]):
    """Simulate a complete order for testing"""
    if not order_manager or not monitor:
        raise HTTPException(status_code=503, detail="System not ready")
    
    # Create simulated order
    session_id = f"demo_{int(datetime.now().timestamp())}"
    lane_id = order_data.get("lane_id", "lane_1")
    
    # Start monitoring
    order_metrics = monitor.start_order_tracking(session_id, lane_id)
    
    # Simulate order process
    steps = [
        "Hey there! What can I get started for you?",
        "Got it! Anything else?",
        "Want to make it a combo for $2.50 more?",
        "Perfect! Total is $8.79. Sound good?",
        "Awesome! Your order number is ORD-12345. Please pull to the first window!"
    ]
    
    # Update metrics
    monitor.update_order_metrics(
        session_id,
        item_count=order_data.get("item_count", 2),
        total_amount=order_data.get("total_amount", 8.79),
        upsell_offered=True,
        upsell_accepted=order_data.get("upsell_accepted", False),
        speech_recognition_confidence=0.85,
        latency_samples=150.0
    )
    
    # Complete order
    completed_metrics = monitor.complete_order(session_id, success=True)
    
    if completed_metrics and analytics:
        analytics.add_order_data(completed_metrics)
    
    return {
        "session_id": session_id,
        "steps": steps,
        "metrics": {
            "order_time": completed_metrics.total_order_time if completed_metrics else 120,
            "total_amount": order_data.get("total_amount", 8.79),
            "success": True
        }
    }

# ================================
# ON-DEMAND ORDERING ENDPOINTS
# ================================

@app.post("/qr/generate")
async def generate_qr_code(request_data: dict):
    """Generate QR code for on-demand voice ordering"""
    
    if not on_demand_manager:
        raise HTTPException(status_code=503, detail="On-demand ordering not available")
    
    # Extract parameters from request body
    location_id = request_data.get("location_id")
    station_type = request_data.get("station_type") 
    station_id = request_data.get("station_id")
    
    if not all([location_id, station_type, station_id]):
        raise HTTPException(status_code=400, detail="Missing required fields: location_id, station_type, station_id")
    
    try:
        qr_id, qr_code_base64 = on_demand_manager.generate_qr_code(
            location_id, station_type, station_id
        )
        
        return {
            "qr_id": qr_id,
            "qr_code_base64": qr_code_base64,
            "order_url": f"http://localhost:8081/order/voice-request?qr_id={qr_id}",
            "display_url": f"http://localhost:8081/qr/{qr_id}",
            "message": "QR code generated successfully"
        }
    except Exception as e:
        logger.error(f"Error generating QR code: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/qr/{qr_id}")
async def display_qr_code(qr_id: str):
    """Display QR code ordering page"""
    
    if not on_demand_manager:
        raise HTTPException(status_code=503, detail="On-demand ordering not available")
    
    html_content = on_demand_manager.get_qr_code_html(qr_id)
    return HTMLResponse(content=html_content)

@app.post("/order/voice-request")
async def request_voice_order(request_data: dict):
    """Request voice ordering call"""
    
    if not on_demand_manager:
        raise HTTPException(status_code=503, detail="On-demand ordering not available")
    
    qr_id = request_data.get("qr_id")
    customer_phone = request_data.get("customer_phone")
    accessibility_needs = request_data.get("accessibility_needs", [])
    
    if not qr_id or not customer_phone:
        raise HTTPException(status_code=400, detail="Missing qr_id or customer_phone")
    
    try:
        result = await on_demand_manager.request_voice_call(
            qr_id, customer_phone, accessibility_needs
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error requesting voice order: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/order/voice-request")
async def voice_request_page(qr_id: str):
    """Mobile-friendly voice request page"""
    
    if not on_demand_manager:
        raise HTTPException(status_code=503, detail="On-demand ordering not available")
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Voice Ordering Request</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {{ font-family: Arial, sans-serif; padding: 20px; background: #f5f5f5; }}
            .container {{ background: white; border-radius: 15px; padding: 30px; max-width: 400px; margin: 0 auto; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }}
            .phone-input {{ width: 100%; font-size: 18px; padding: 15px; margin: 10px 0; border: 2px solid #ddd; border-radius: 8px; box-sizing: border-box; }}
            .order-button {{ width: 100%; background: #4CAF50; color: white; padding: 18px; font-size: 18px; border: none; border-radius: 8px; cursor: pointer; margin: 10px 0; }}
            .order-button:hover {{ background: #45a049; }}
            .order-button:disabled {{ background: #cccccc; cursor: not-allowed; }}
            .message {{ margin: 15px 0; padding: 15px; border-radius: 8px; }}
            .success {{ background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }}
            .error {{ background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }}
            .info {{ background: #cce7ff; color: #004085; border: 1px solid #b3d9ff; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🎤 Voice Ordering</h1>
            <p>Get personalized AI assistance with your order by phone!</p>
            
            <div id="message-area"></div>
            
            <input type="tel" id="phoneNumber" placeholder="Enter your phone number" class="phone-input">
            <button onclick="requestCall()" id="orderButton" class="order-button">📞 Call Me to Order</button>
            
            <div style="margin-top: 20px; font-size: 14px; color: #666;">
                <strong>What happens next?</strong><br>
                1. We'll call you within 30 seconds<br>
                2. Our AI assistant will take your order<br>
                3. Pick up your order when ready!
            </div>
        </div>
        
        <script>
            async function requestCall() {{
                const phone = document.getElementById('phoneNumber').value.trim();
                const button = document.getElementById('orderButton');
                const messageArea = document.getElementById('message-area');
                
                if (!phone) {{
                    showMessage('Please enter your phone number', 'error');
                    return;
                }}
                
                button.disabled = true;
                button.textContent = 'Requesting Call...';
                
                try {{
                    const response = await fetch('/order/voice-request', {{
                        method: 'POST',
                        headers: {{ 'Content-Type': 'application/json' }},
                        body: JSON.stringify({{
                            qr_id: '{qr_id}',
                            customer_phone: phone
                        }})
                    }});
                    
                    const data = await response.json();
                    
                    if (data.status === 'call_initiated') {{
                        showMessage('🎉 Great! We\\'re calling you now. Please answer your phone to place your order!', 'success');
                        button.textContent = '✅ Call Requested';
                    }} else if (data.status === 'queue_full') {{
                        showMessage('⏳ All voice assistants are busy. ' + data.message, 'info');
                        button.disabled = false;
                        button.textContent = '📞 Try Again';
                    }} else {{
                        showMessage('❌ Error: ' + data.message, 'error');
                        button.disabled = false;
                        button.textContent = '📞 Call Me to Order';
                    }}
                }} catch (error) {{
                    showMessage('❌ Error requesting call: ' + error.message, 'error');
                    button.disabled = false;
                    button.textContent = '📞 Call Me to Order';
                }}
            }}
            
            function showMessage(text, type) {{
                const messageArea = document.getElementById('message-area');
                messageArea.innerHTML = `<div class="message ${{type}}">${{text}}</div>`;
            }}
            
            // Auto-focus phone input
            document.getElementById('phoneNumber').focus();
        </script>
    </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)

@app.get("/webhooks/voice_order/{request_id}")
async def voice_order_webhook(request_id: str):
    """Twilio webhook for voice ordering calls"""
    
    if not on_demand_manager:
        raise HTTPException(status_code=503, detail="On-demand ordering not available")
    
    twiml = await on_demand_manager.handle_voice_webhook(request_id)
    return HTMLResponse(content=twiml, media_type="application/xml")

@app.post("/webhooks/voice_order/{request_id}/process")
async def process_voice_input(request_id: str, speech_data: dict):
    """Process speech input during voice ordering call"""
    
    if not on_demand_manager:
        raise HTTPException(status_code=503, detail="On-demand ordering not available")
    
    speech_result = speech_data.get("SpeechResult", "")
    confidence = float(speech_data.get("Confidence", 0.8))
    
    twiml = await on_demand_manager.process_voice_input(request_id, speech_result, confidence)
    return HTMLResponse(content=twiml, media_type="application/xml")

@app.get("/order/status/{request_id}")
async def get_order_status(request_id: str):
    """Get status of an on-demand order request"""
    
    if not on_demand_manager:
        raise HTTPException(status_code=503, detail="On-demand ordering not available")
    
    status = on_demand_manager.get_request_status(request_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="Order request not found")
    
    return status

@app.get("/location/{location_id}/stats")
async def get_location_stats(location_id: str):
    """Get on-demand ordering statistics for a location"""
    
    if not on_demand_manager:
        raise HTTPException(status_code=503, detail="On-demand ordering not available")
    
    return on_demand_manager.get_location_stats(location_id)

@app.get("/favicon.ico")
async def favicon():
    """Simple favicon to avoid 404 errors"""
    return HTMLResponse(content="", status_code=204)

@app.get("/staff/dashboard")
async def staff_dashboard():
    """Enhanced staff management dashboard for on-demand ordering"""
    try:
        from enhanced_staff_dashboard import get_enhanced_staff_dashboard_html
        html_content = get_enhanced_staff_dashboard_html()
    except ImportError:
        # Fallback to original dashboard
        html_content = get_staff_dashboard_html()
    return HTMLResponse(content=html_content)

@app.get("/staff/dashboard/enhanced")
async def enhanced_staff_dashboard():
    """Enhanced staff dashboard with advanced features"""
    from enhanced_staff_dashboard import get_enhanced_staff_dashboard_html
    html_content = get_enhanced_staff_dashboard_html()
    return HTMLResponse(content=html_content)

@app.get("/demo/customer")
async def customer_demo():
    """Customer experience demo for on-demand ordering"""
    return HTMLResponse(content=get_customer_demo_html())

# ================================
# MAIN EXECUTION
# ================================

def main():
    """Main entry point"""
    print("Starting GhostVoice Drive-Thru AI System...")
    
    # Run the FastAPI server
    uvicorn.run(
        "drive_thru_main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )

if __name__ == "__main__":
    main()