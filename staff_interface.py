"""
Staff Management Interface for On-Demand Voice Ordering
QR code generation and order monitoring dashboard for restaurant staff
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

logger = logging.getLogger(__name__)

def get_staff_dashboard_html() -> str:
    """Generate staff dashboard HTML for managing on-demand ordering"""
    
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>GhostVoice Staff Dashboard - On-Demand Ordering</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 20px; background: #f0f2f5; }
            .header { background: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
            .dashboard { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
            .panel { background: white; border-radius: 10px; padding: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
            .panel h3 { margin-top: 0; color: #333; border-bottom: 2px solid #4CAF50; padding-bottom: 10px; }
            .qr-generator { margin-bottom: 20px; }
            .form-group { margin-bottom: 15px; }
            .form-group label { display: block; margin-bottom: 5px; font-weight: bold; color: #555; }
            .form-group select, .form-group input { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 5px; font-size: 14px; }
            .btn { padding: 12px 20px; border: none; border-radius: 5px; cursor: pointer; font-size: 14px; font-weight: bold; }
            .btn-primary { background: #4CAF50; color: white; }
            .btn-primary:hover { background: #45a049; }
            .btn-secondary { background: #6c757d; color: white; }
            .btn-danger { background: #dc3545; color: white; }
            .qr-display { text-align: center; margin: 20px 0; padding: 20px; background: #f8f9fa; border-radius: 5px; }
            .qr-code-img { max-width: 200px; margin: 10px 0; }
            .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 15px; margin-bottom: 20px; }
            .stat-card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; }
            .stat-value { font-size: 28px; font-weight: bold; margin-bottom: 5px; }
            .stat-label { font-size: 14px; opacity: 0.9; }
            .order-list { max-height: 400px; overflow-y: auto; }
            .order-item { padding: 15px; border: 1px solid #eee; border-radius: 5px; margin-bottom: 10px; background: #f9f9f9; }
            .order-header { display: flex; justify-content: between; align-items: center; margin-bottom: 10px; }
            .order-status { padding: 4px 8px; border-radius: 12px; font-size: 12px; font-weight: bold; }
            .status-calling { background: #fff3cd; color: #856404; }
            .status-connected { background: #d4edda; color: #155724; }
            .status-completed { background: #d1ecf1; color: #0c5460; }
            .status-failed { background: #f8d7da; color: #721c24; }
            .message { padding: 15px; border-radius: 5px; margin: 15px 0; }
            .message.success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
            .message.error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
            .refresh-btn { position: fixed; bottom: 20px; right: 20px; width: 60px; height: 60px; border-radius: 50%; background: #4CAF50; color: white; border: none; font-size: 20px; cursor: pointer; box-shadow: 0 4px 8px rgba(0,0,0,0.2); }
            @media (max-width: 768px) {
                .dashboard { grid-template-columns: 1fr; }
                .stats-grid { grid-template-columns: repeat(2, 1fr); }
            }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🎤 GhostVoice Staff Dashboard</h1>
            <p>Manage on-demand voice ordering for your restaurant</p>
        </div>
        
        <div class="dashboard">
            <!-- QR Code Generation Panel -->
            <div class="panel">
                <h3>📱 Generate QR Codes</h3>
                
                <div class="qr-generator">
                    <div class="form-group">
                        <label for="locationId">Location ID:</label>
                        <input type="text" id="locationId" placeholder="e.g., store_001" value="store_001">
                    </div>
                    
                    <div class="form-group">
                        <label for="stationType">Station Type:</label>
                        <select id="stationType">
                            <option value="register">Cash Register</option>
                            <option value="kiosk">Digital Kiosk</option>
                            <option value="table">Table Service</option>
                            <option value="counter">Service Counter</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label for="stationId">Station ID:</label>
                        <input type="text" id="stationId" placeholder="e.g., reg_01, table_05">
                    </div>
                    
                    <button onclick="generateQR()" class="btn btn-primary">Generate QR Code</button>
                </div>
                
                <div id="qrDisplay" class="qr-display" style="display: none;">
                    <h4>QR Code Generated!</h4>
                    <div id="qrCodeContainer"></div>
                    <div id="qrUrls"></div>
                    <button onclick="printQR()" class="btn btn-secondary">Print QR Code</button>
                </div>
            </div>
            
            <!-- Statistics Panel -->
            <div class="panel">
                <h3>📊 Live Statistics</h3>
                
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-value" id="activeCalls">0</div>
                        <div class="stat-label">Active Calls</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="completedToday">0</div>
                        <div class="stat-label">Completed Today</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="avgWaitTime">30s</div>
                        <div class="stat-label">Avg Wait Time</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="queueCapacity">10</div>
                        <div class="stat-label">Queue Capacity</div>
                    </div>
                </div>
                
                <div id="messageArea"></div>
            </div>
        </div>
        
        <!-- Active Orders Panel -->
        <div class="panel" style="margin-top: 20px;">
            <h3>📞 Active Voice Orders</h3>
            <div id="ordersList" class="order-list">
                <p style="text-align: center; color: #666;">No active orders</p>
            </div>
        </div>
        
        <button onclick="refreshData()" class="refresh-btn" title="Refresh Data">🔄</button>
        
        <script>
            let refreshInterval;
            
            async function generateQR() {
                const locationId = document.getElementById('locationId').value.trim();
                const stationType = document.getElementById('stationType').value;
                const stationId = document.getElementById('stationId').value.trim();
                
                if (!locationId || !stationId) {
                    showMessage('Please fill in all fields', 'error');
                    return;
                }
                
                try {
                    const response = await fetch('/qr/generate', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            location_id: locationId,
                            station_type: stationType,
                            station_id: stationId
                        })
                    });
                    
                    const data = await response.json();
                    
                    if (response.ok) {
                        displayQRCode(data);
                        showMessage('QR code generated successfully!', 'success');
                    } else {
                        showMessage('Error: ' + data.detail, 'error');
                    }
                } catch (error) {
                    showMessage('Error generating QR code: ' + error.message, 'error');
                }
            }
            
            function displayQRCode(data) {
                const qrDisplay = document.getElementById('qrDisplay');
                const qrContainer = document.getElementById('qrCodeContainer');
                const qrUrls = document.getElementById('qrUrls');
                
                qrContainer.innerHTML = `
                    <img src="data:image/png;base64,${data.qr_code_base64}" class="qr-code-img" alt="QR Code">
                    <p><strong>QR ID:</strong> ${data.qr_id}</p>
                `;
                
                qrUrls.innerHTML = `
                    <p><strong>Order URL:</strong><br>
                    <a href="${data.order_url}" target="_blank">${data.order_url}</a></p>
                    <p><strong>Display URL:</strong><br>
                    <a href="${data.display_url}" target="_blank">${data.display_url}</a></p>
                `;
                
                qrDisplay.style.display = 'block';
                
                // Store for printing
                window.currentQRData = data;
            }
            
            function printQR() {
                if (!window.currentQRData) return;
                
                const printWindow = window.open('', '_blank');
                printWindow.document.write(`
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <title>QR Code - ${window.currentQRData.qr_id}</title>
                        <style>
                            body { font-family: Arial, sans-serif; text-align: center; padding: 20px; }
                            .qr-code { max-width: 300px; margin: 20px auto; }
                            .info { margin: 20px 0; }
                        </style>
                    </head>
                    <body>
                        <h1>🎤 Voice Ordering Available</h1>
                        <p>Scan this QR code to order by voice</p>
                        <img src="data:image/png;base64,${window.currentQRData.qr_code_base64}" class="qr-code">
                        <div class="info">
                            <p><strong>QR ID:</strong> ${window.currentQRData.qr_id}</p>
                            <p><strong>Instructions:</strong></p>
                            <ol style="text-align: left; max-width: 400px; margin: 0 auto;">
                                <li>Scan QR code with phone camera</li>
                                <li>Enter your phone number</li>
                                <li>Wait for our call</li>
                                <li>Place your order by voice</li>
                            </ol>
                        </div>
                    </body>
                    </html>
                `);
                printWindow.document.close();
                printWindow.print();
            }
            
            async function refreshData() {
                await Promise.all([
                    updateStats(),
                    updateActiveOrders()
                ]);
            }
            
            async function updateStats() {
                try {
                    const response = await fetch('/location/store_001/stats');
                    const stats = await response.json();
                    
                    document.getElementById('activeCalls').textContent = stats.active_calls;
                    document.getElementById('completedToday').textContent = stats.completed_orders_today;
                    document.getElementById('avgWaitTime').textContent = stats.average_wait_time + 's';
                    document.getElementById('queueCapacity').textContent = stats.queue_capacity;
                } catch (error) {
                    console.error('Error updating stats:', error);
                }
            }
            
            async function updateActiveOrders() {
                // This would fetch active orders from an endpoint
                // For now, we'll show a placeholder
                const ordersList = document.getElementById('ordersList');
                ordersList.innerHTML = '<p style="text-align: center; color: #666;">No active orders</p>';
            }
            
            function showMessage(text, type) {
                const messageArea = document.getElementById('messageArea');
                messageArea.innerHTML = `<div class="message ${type}">${text}</div>`;
                
                setTimeout(() => {
                    messageArea.innerHTML = '';
                }, 5000);
            }
            
            function getStatusClass(status) {
                const statusMap = {
                    'calling': 'status-calling',
                    'connected': 'status-connected',
                    'completed': 'status-completed',
                    'failed': 'status-failed'
                };
                return statusMap[status] || 'status-calling';
            }
            
            // Initialize
            refreshData();
            refreshInterval = setInterval(refreshData, 10000); // Refresh every 10 seconds
            
            // Cleanup on page unload
            window.addEventListener('beforeunload', () => {
                if (refreshInterval) {
                    clearInterval(refreshInterval);
                }
            });
        </script>
    </body>
    </html>
    """

def get_customer_demo_html() -> str:
    """Generate customer demo page for on-demand ordering"""
    
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Voice Ordering Demo - Customer Experience</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: Arial, sans-serif; margin: 0; padding: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
            .container { max-width: 500px; margin: 0 auto; padding: 20px; }
            .restaurant-header { text-align: center; color: white; margin-bottom: 30px; }
            .scenario-card { background: white; border-radius: 15px; padding: 30px; margin-bottom: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }
            .scenario-title { font-size: 24px; font-weight: bold; margin-bottom: 15px; color: #333; }
            .scenario-desc { color: #666; line-height: 1.6; margin-bottom: 20px; }
            .qr-demo { text-align: center; padding: 20px; background: #f8f9fa; border-radius: 10px; margin: 20px 0; }
            .qr-placeholder { width: 150px; height: 150px; background: #333; margin: 0 auto 15px; border-radius: 10px; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; }
            .try-button { width: 100%; background: #4CAF50; color: white; padding: 15px; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; margin: 10px 0; }
            .try-button:hover { background: #45a049; }
            .benefit { display: flex; align-items: center; margin: 10px 0; }
            .benefit-icon { font-size: 20px; margin-right: 10px; }
            .footer { text-align: center; color: white; margin-top: 30px; font-size: 14px; opacity: 0.8; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="restaurant-header">
                <h1>🍔 GhostBurger Express</h1>
                <p>Experience the future of ordering</p>
            </div>
            
            <div class="scenario-card">
                <div class="scenario-title">😤 Scenario: Busy Restaurant</div>
                <div class="scenario-desc">
                    It's lunch rush hour. All staff are busy with other customers, 
                    and the digital kiosks have a long line. But you don't have to wait anymore...
                </div>
                
                <div class="qr-demo">
                    <div class="qr-placeholder">QR CODE</div>
                    <p><strong>Scan to order by voice!</strong></p>
                    <button onclick="generateDemoQR()" class="try-button">🔗 Generate Demo QR Code</button>
                </div>
                
                <div style="margin-top: 20px;">
                    <div class="benefit">
                        <div class="benefit-icon">⚡</div>
                        <div><strong>Instant Service:</strong> No waiting for staff availability</div>
                    </div>
                    <div class="benefit">
                        <div class="benefit-icon">🎤</div>
                        <div><strong>Natural Ordering:</strong> Just speak your order naturally</div>
                    </div>
                    <div class="benefit">
                        <div class="benefit-icon">♿</div>
                        <div><strong>Accessible:</strong> Perfect for customers who struggle with kiosks</div>
                    </div>
                    <div class="benefit">
                        <div class="benefit-icon">📱</div>
                        <div><strong>No App Needed:</strong> Works with any phone camera</div>
                    </div>
                </div>
            </div>
            
            <div class="scenario-card">
                <div class="scenario-title">🚶‍♀️ How it works:</div>
                <ol style="line-height: 1.8;">
                    <li><strong>Scan QR code</strong> with your phone camera</li>
                    <li><strong>Enter your phone number</strong> on the webpage</li>
                    <li><strong>Answer the call</strong> from our AI assistant (usually within 30 seconds)</li>
                    <li><strong>Place your order</strong> naturally by voice</li>
                    <li><strong>Pick up when ready</strong> - no need to wait in line!</li>
                </ol>
                
                <button onclick="tryDemo()" class="try-button">🎮 Try Interactive Demo</button>
            </div>
            
            <div class="footer">
                <p>Powered by GhostVoice AI Technology</p>
                <p>Making restaurants more accessible and efficient</p>
            </div>
        </div>
        
        <script>
            async function generateDemoQR() {
                try {
                    const response = await fetch('/qr/generate', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            location_id: 'demo_location',
                            station_type: 'register',
                            station_id: 'demo_reg_01'
                        })
                    });
                    
                    const data = await response.json();
                    
                    if (response.ok) {
                        // Open the QR code display page
                        window.open(data.display_url, '_blank');
                    } else {
                        alert('Error generating QR code: ' + data.detail);
                    }
                } catch (error) {
                    alert('Error: ' + error.message);
                }
            }
            
            function tryDemo() {
                // Open the main demo page
                window.open('/demo', '_blank');
            }
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    print("Staff management interface module loaded")
    print("Access dashboard at /staff/dashboard")
    print("Access customer demo at /demo/customer")