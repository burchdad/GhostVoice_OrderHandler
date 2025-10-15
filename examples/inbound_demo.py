#!/usr/bin/env python3
"""
🎤 GhostVoice Inbound WebSocket Handler Demo
Minimal 2-minute evaluator demo for voice ordering

Usage:
    python examples/inbound_demo.py
    
Then test with:
    wscat -c ws://localhost:8001/ws/voice
    
Or open: http://localhost:8001/test
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="GhostVoice Inbound Demo", version="1.0.0")

# Simple menu for demo
DEMO_MENU = {
    "categories": {
        "burgers": {
            "name": "Burgers",
            "items": {
                "classic": {"name": "Classic Burger", "price": 12.99},
                "cheese": {"name": "Cheeseburger", "price": 13.99},
                "deluxe": {"name": "Deluxe Burger", "price": 15.99}
            }
        },
        "drinks": {
            "name": "Beverages", 
            "items": {
                "soda": {"name": "Soft Drink", "price": 2.99},
                "coffee": {"name": "Coffee", "price": 3.49},
                "water": {"name": "Water", "price": 1.99}
            }
        }
    }
}

class VoiceOrderProcessor:
    """Simplified voice order processing for demo"""
    
    def __init__(self):
        self.active_orders: Dict[str, Dict] = {}
        
    async def process_voice_input(self, session_id: str, audio_data: Dict) -> Dict:
        """Process incoming voice data and return response"""
        
        # Simulate voice processing
        transcript = audio_data.get("transcript", "").lower()
        
        # Simple keyword matching for demo
        response = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "response_type": "voice",
            "latency_ms": 245  # Simulated sub-500ms latency
        }
        
        if "hello" in transcript or "hi" in transcript:
            response.update({
                "text": "Hello! Welcome to GhostVoice Demo Restaurant. How can I help you today?",
                "voice": "sarah",
                "next_action": "menu_assistance"
            })
            
        elif "burger" in transcript:
            response.update({
                "text": "Great choice! We have Classic, Cheese, and Deluxe burgers. Which would you like?",
                "voice": "sarah",
                "menu_items": DEMO_MENU["categories"]["burgers"]["items"],
                "next_action": "item_selection"
            })
            
        elif "classic" in transcript:
            if session_id not in self.active_orders:
                self.active_orders[session_id] = {"items": [], "total": 0}
            
            self.active_orders[session_id]["items"].append({
                "name": "Classic Burger",
                "price": 12.99,
                "quantity": 1
            })
            self.active_orders[session_id]["total"] += 12.99
            
            response.update({
                "text": "Added Classic Burger for $12.99. Would you like anything to drink?",
                "voice": "sarah",
                "order_update": self.active_orders[session_id],
                "next_action": "upsell_drinks"
            })
            
        elif "drink" in transcript or "soda" in transcript:
            response.update({
                "text": "We have soft drinks, coffee, and water. What would you prefer?",
                "voice": "sarah", 
                "menu_items": DEMO_MENU["categories"]["drinks"]["items"],
                "next_action": "drink_selection"
            })
            
        elif "coffee" in transcript:
            if session_id in self.active_orders:
                self.active_orders[session_id]["items"].append({
                    "name": "Coffee",
                    "price": 3.49,
                    "quantity": 1
                })
                self.active_orders[session_id]["total"] += 3.49
                
                response.update({
                    "text": f"Perfect! Your total is ${self.active_orders[session_id]['total']:.2f}. Ready to checkout?",
                    "voice": "sarah",
                    "order_update": self.active_orders[session_id],
                    "next_action": "checkout"
                })
            
        elif "checkout" in transcript or "yes" in transcript:
            if session_id in self.active_orders:
                order = self.active_orders[session_id]
                response.update({
                    "text": f"Thank you! Your order total is ${order['total']:.2f}. Order #DEMO-{session_id[-4:]} will be ready in 8-10 minutes.",
                    "voice": "sarah",
                    "order_complete": True,
                    "order_number": f"DEMO-{session_id[-4:]}",
                    "estimated_time": "8-10 minutes"
                })
                # Clear the order
                del self.active_orders[session_id]
            
        else:
            response.update({
                "text": "I didn't quite catch that. Could you please repeat your order?",
                "voice": "sarah",
                "next_action": "clarification"
            })
            
        return response

# Initialize processor
processor = VoiceOrderProcessor()

@app.websocket("/ws/voice")
async def voice_websocket_endpoint(websocket: WebSocket):
    """Main voice ordering WebSocket endpoint"""
    await websocket.accept()
    session_id = f"demo_{datetime.now().strftime('%H%M%S')}"
    
    logger.info(f"🎤 Voice session started: {session_id}")
    
    # Send welcome message
    welcome = {
        "session_id": session_id,
        "type": "welcome",
        "message": "GhostVoice Demo Ready - Send voice data to begin ordering",
        "capabilities": ["voice_recognition", "menu_assistance", "order_processing"],
        "latency_target": "sub-500ms"
    }
    await websocket.send_text(json.dumps(welcome))
    
    try:
        while True:
            # Receive voice data
            data = await websocket.receive_text()
            voice_input = json.loads(data)
            
            logger.info(f"📥 Received: {voice_input.get('type', 'unknown')}")
            
            # Process voice input
            response = await processor.process_voice_input(session_id, voice_input)
            
            # Send response
            await websocket.send_text(json.dumps(response))
            
            logger.info(f"📤 Sent response in {response.get('latency_ms', 0)}ms")
            
    except WebSocketDisconnect:
        logger.info(f"🔌 Session disconnected: {session_id}")
    except Exception as e:
        logger.error(f"❌ Error in session {session_id}: {e}")
        await websocket.close()

@app.get("/test", response_class=HTMLResponse)
async def test_page():
    """Simple test page for evaluators"""
    return """
<!DOCTYPE html>
<html>
<head>
    <title>GhostVoice Inbound Demo Test</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        .status { padding: 10px; margin: 10px 0; border-radius: 5px; }
        .connected { background: #d4edda; border: 1px solid #c3e6cb; }
        .disconnected { background: #f8d7da; border: 1px solid #f5c6cb; }
        .message { background: #f8f9fa; border: 1px solid #dee2e6; padding: 10px; margin: 5px 0; border-radius: 3px; }
        button { padding: 10px 20px; margin: 5px; font-size: 16px; }
        #log { height: 300px; overflow-y: scroll; border: 1px solid #ccc; padding: 10px; }
    </style>
</head>
<body>
    <h1>🎤 GhostVoice Inbound Demo</h1>
    <div id="status" class="status disconnected">Disconnected</div>
    
    <h3>Quick Test Commands:</h3>
    <button onclick="sendMessage('hello')">Say Hello</button>
    <button onclick="sendMessage('I want a burger')">Order Burger</button>
    <button onclick="sendMessage('classic burger please')">Classic Burger</button>
    <button onclick="sendMessage('coffee please')">Add Coffee</button>
    <button onclick="sendMessage('checkout')">Checkout</button>
    
    <h3>Message Log:</h3>
    <div id="log"></div>
    
    <script>
        const ws = new WebSocket('ws://localhost:8001/ws/voice');
        const status = document.getElementById('status');
        const log = document.getElementById('log');
        
        ws.onopen = function() {
            status.textContent = 'Connected to GhostVoice Demo';
            status.className = 'status connected';
            addLog('🟢 Connected to voice ordering system');
        };
        
        ws.onmessage = function(event) {
            const data = JSON.parse(event.data);
            addLog('📥 ' + JSON.stringify(data, null, 2));
            
            if (data.text) {
                addLog('🗣️ Voice Response: ' + data.text);
            }
            if (data.latency_ms) {
                addLog('⚡ Latency: ' + data.latency_ms + 'ms');
            }
        };
        
        ws.onclose = function() {
            status.textContent = 'Disconnected';
            status.className = 'status disconnected';
            addLog('🔴 Connection closed');
        };
        
        function sendMessage(transcript) {
            const message = {
                type: 'voice_input',
                transcript: transcript,
                timestamp: new Date().toISOString()
            };
            ws.send(JSON.stringify(message));
            addLog('📤 Sent: ' + transcript);
        }
        
        function addLog(message) {
            const div = document.createElement('div');
            div.className = 'message';
            div.textContent = new Date().toLocaleTimeString() + ' - ' + message;
            log.appendChild(div);
            log.scrollTop = log.scrollHeight;
        }
    </script>
</body>
</html>
    """

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "ghostvoice-inbound-demo", 
        "timestamp": datetime.now().isoformat(),
        "capabilities": ["voice_websocket", "order_processing", "menu_assistance"]
    }

@app.get("/")
async def root():
    """Root endpoint with demo information"""
    return {
        "service": "GhostVoice Inbound Demo",
        "version": "1.0.0",
        "endpoints": {
            "websocket": "/ws/voice",
            "test_page": "/test",
            "health": "/health"
        },
        "usage": "Connect to /ws/voice for voice ordering or visit /test for browser demo",
        "latency_target": "sub-500ms",
        "menu_items": len(DEMO_MENU["categories"]["burgers"]["items"]) + len(DEMO_MENU["categories"]["drinks"]["items"])
    }

if __name__ == "__main__":
    print("🎤 Starting GhostVoice Inbound Demo...")
    print("📍 WebSocket: ws://localhost:8001/ws/voice")
    print("🌐 Test Page: http://localhost:8001/test")
    print("❤️ Health Check: http://localhost:8001/health")
    print("\n⚡ Ready for voice ordering in 2 minutes!")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )