"""
Enhanced Staff Dashboard with Dark Mode, Keyboard Shortcuts, and Advanced UX
Comprehensive staff interface improvements for GhostVoice system
"""

import json
from datetime import datetime
from typing import Dict, List, Optional, Any

def get_enhanced_staff_dashboard_html() -> str:
    """Generate enhanced staff dashboard with advanced UX features"""
    
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>GhostVoice Enhanced Staff Dashboard</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <meta charset="UTF-8">
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
        <style>
            /* CSS Variables for theming */
            :root {
                --primary-color: #4CAF50;
                --secondary-color: #2196F3;
                --accent-color: #FF9800;
                --success-color: #4CAF50;
                --warning-color: #FF9800;
                --error-color: #F44336;
                --text-color: #333;
                --background-color: #f0f2f5;
                --card-background: #ffffff;
                --border-color: #e0e0e0;
                --shadow: 0 2px 4px rgba(0,0,0,0.1);
                --transition: all 0.3s ease;
            }

            /* Dark mode variables */
            [data-theme="dark"] {
                --text-color: #e0e0e0;
                --background-color: #121212;
                --card-background: #1e1e1e;
                --border-color: #333;
                --shadow: 0 2px 4px rgba(0,0,0,0.3);
            }

            /* Base styles */
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }

            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: var(--background-color);
                color: var(--text-color);
                transition: var(--transition);
                overflow-x: hidden;
            }

            /* Layout */
            .header {
                background: var(--card-background);
                padding: 20px;
                box-shadow: var(--shadow);
                position: sticky;
                top: 0;
                z-index: 100;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }

            .header-left h1 {
                color: var(--primary-color);
                margin-bottom: 5px;
            }

            .header-controls {
                display: flex;
                gap: 15px;
                align-items: center;
            }

            .theme-toggle {
                background: var(--secondary-color);
                color: white;
                border: none;
                padding: 10px 15px;
                border-radius: 8px;
                cursor: pointer;
                transition: var(--transition);
                display: flex;
                align-items: center;
                gap: 8px;
            }

            .theme-toggle:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 8px rgba(0,0,0,0.2);
            }

            .shortcuts-help {
                background: var(--accent-color);
                color: white;
                border: none;
                padding: 10px 15px;
                border-radius: 8px;
                cursor: pointer;
                transition: var(--transition);
            }

            .dashboard {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
                padding: 20px;
                max-width: 1400px;
                margin: 0 auto;
            }

            /* Cards */
            .panel {
                background: var(--card-background);
                border-radius: 15px;
                padding: 25px;
                box-shadow: var(--shadow);
                border: 1px solid var(--border-color);
                transition: var(--transition);
                position: relative;
                overflow: hidden;
            }

            .panel:hover {
                transform: translateY(-2px);
                box-shadow: 0 8px 25px rgba(0,0,0,0.15);
            }

            .panel::before {
                content: '';
                position: absolute;
                top: 0;
                left: 0;
                right: 0;
                height: 4px;
                background: linear-gradient(90deg, var(--primary-color), var(--secondary-color));
            }

            .panel h3 {
                margin-bottom: 20px;
                color: var(--text-color);
                display: flex;
                align-items: center;
                gap: 10px;
            }

            /* Enhanced form controls */
            .form-group {
                margin-bottom: 20px;
                position: relative;
            }

            .form-group label {
                display: block;
                margin-bottom: 8px;
                font-weight: 600;
                color: var(--text-color);
                font-size: 14px;
            }

            .form-control {
                width: 100%;
                padding: 12px 16px;
                border: 2px solid var(--border-color);
                border-radius: 8px;
                background: var(--card-background);
                color: var(--text-color);
                font-size: 14px;
                transition: var(--transition);
            }

            .form-control:focus {
                outline: none;
                border-color: var(--primary-color);
                box-shadow: 0 0 0 3px rgba(76, 175, 80, 0.1);
            }

            /* Enhanced buttons */
            .btn {
                padding: 12px 24px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
                font-weight: 600;
                transition: var(--transition);
                display: inline-flex;
                align-items: center;
                gap: 8px;
                text-decoration: none;
                position: relative;
                overflow: hidden;
            }

            .btn::before {
                content: '';
                position: absolute;
                top: 0;
                left: -100%;
                width: 100%;
                height: 100%;
                background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
                transition: left 0.5s;
            }

            .btn:hover::before {
                left: 100%;
            }

            .btn-primary {
                background: var(--primary-color);
                color: white;
            }

            .btn-secondary {
                background: var(--secondary-color);
                color: white;
            }

            .btn-warning {
                background: var(--warning-color);
                color: white;
            }

            .btn:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            }

            /* Stats grid with animations */
            .stats-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
                gap: 15px;
                margin-bottom: 25px;
            }

            .stat-card {
                background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
                color: white;
                padding: 20px;
                border-radius: 12px;
                text-align: center;
                transition: var(--transition);
                position: relative;
                overflow: hidden;
            }

            .stat-card::before {
                content: '';
                position: absolute;
                top: -50%;
                right: -50%;
                width: 100%;
                height: 100%;
                background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
                animation: pulse 3s infinite;
            }

            @keyframes pulse {
                0%, 100% { transform: scale(1); opacity: 0.5; }
                50% { transform: scale(1.1); opacity: 0.8; }
            }

            .stat-value {
                font-size: 32px;
                font-weight: bold;
                margin-bottom: 8px;
                position: relative;
                z-index: 1;
            }

            .stat-label {
                font-size: 14px;
                opacity: 0.9;
                position: relative;
                z-index: 1;
            }

            /* QR Code display enhancements */
            .qr-display {
                text-align: center;
                margin: 20px 0;
                padding: 25px;
                background: linear-gradient(145deg, #f8f9fa, #e9ecef);
                border-radius: 15px;
                border: 2px dashed var(--border-color);
                transition: var(--transition);
            }

            .qr-display:hover {
                border-color: var(--primary-color);
                background: linear-gradient(145deg, #e8f5e8, #d4edda);
            }

            .qr-code-img {
                max-width: 200px;
                margin: 15px 0;
                border-radius: 10px;
                box-shadow: var(--shadow);
                transition: var(--transition);
            }

            .qr-code-img:hover {
                transform: scale(1.05);
                box-shadow: 0 8px 25px rgba(0,0,0,0.15);
            }

            /* Order list enhancements */
            .order-list {
                max-height: 400px;
                overflow-y: auto;
                padding-right: 10px;
            }

            .order-list::-webkit-scrollbar {
                width: 8px;
            }

            .order-list::-webkit-scrollbar-track {
                background: var(--background-color);
                border-radius: 4px;
            }

            .order-list::-webkit-scrollbar-thumb {
                background: var(--border-color);
                border-radius: 4px;
            }

            .order-list::-webkit-scrollbar-thumb:hover {
                background: var(--primary-color);
            }

            .order-item {
                padding: 20px;
                border: 1px solid var(--border-color);
                border-radius: 12px;
                margin-bottom: 15px;
                background: var(--card-background);
                transition: var(--transition);
                position: relative;
                overflow: hidden;
            }

            .order-item:hover {
                border-color: var(--primary-color);
                transform: translateX(5px);
                box-shadow: var(--shadow);
            }

            .order-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 15px;
            }

            .order-status {
                padding: 6px 12px;
                border-radius: 20px;
                font-size: 12px;
                font-weight: bold;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }

            .status-calling {
                background: #fff3cd;
                color: #856404;
                border: 1px solid #ffeaa7;
            }

            .status-connected {
                background: #d4edda;
                color: #155724;
                border: 1px solid #c3e6cb;
            }

            .status-completed {
                background: #d1ecf1;
                color: #0c5460;
                border: 1px solid #bee5eb;
            }

            .status-failed {
                background: #f8d7da;
                color: #721c24;
                border: 1px solid #f5c6cb;
            }

            /* Notifications and messages */
            .notification {
                position: fixed;
                top: 20px;
                right: 20px;
                padding: 15px 20px;
                border-radius: 8px;
                color: white;
                font-weight: 600;
                z-index: 1000;
                transform: translateX(100%);
                transition: transform 0.3s ease;
                box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            }

            .notification.show {
                transform: translateX(0);
            }

            .notification.success {
                background: var(--success-color);
            }

            .notification.error {
                background: var(--error-color);
            }

            .notification.warning {
                background: var(--warning-color);
            }

            /* Keyboard shortcuts modal */
            .modal {
                display: none;
                position: fixed;
                z-index: 1000;
                left: 0;
                top: 0;
                width: 100%;
                height: 100%;
                background-color: rgba(0,0,0,0.5);
                backdrop-filter: blur(5px);
            }

            .modal.show {
                display: flex;
                align-items: center;
                justify-content: center;
            }

            .modal-content {
                background: var(--card-background);
                padding: 30px;
                border-radius: 15px;
                max-width: 600px;
                width: 90%;
                max-height: 80vh;
                overflow-y: auto;
                position: relative;
                animation: modalSlideIn 0.3s ease;
            }

            @keyframes modalSlideIn {
                from {
                    opacity: 0;
                    transform: translateY(-50px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }

            .modal-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 20px;
                padding-bottom: 15px;
                border-bottom: 2px solid var(--border-color);
            }

            .close-modal {
                background: none;
                border: none;
                font-size: 24px;
                cursor: pointer;
                color: var(--text-color);
                padding: 5px;
                border-radius: 50%;
                transition: var(--transition);
            }

            .close-modal:hover {
                background: var(--error-color);
                color: white;
            }

            .shortcut-list {
                display: grid;
                gap: 15px;
            }

            .shortcut-item {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 12px 15px;
                background: var(--background-color);
                border-radius: 8px;
                border: 1px solid var(--border-color);
            }

            .shortcut-key {
                background: var(--text-color);
                color: var(--card-background);
                padding: 4px 8px;
                border-radius: 4px;
                font-family: 'Courier New', monospace;
                font-weight: bold;
                font-size: 12px;
            }

            /* Responsive design */
            @media (max-width: 768px) {
                .dashboard {
                    grid-template-columns: 1fr;
                    padding: 15px;
                }

                .stats-grid {
                    grid-template-columns: repeat(2, 1fr);
                }

                .header {
                    flex-direction: column;
                    gap: 15px;
                    text-align: center;
                }

                .header-controls {
                    flex-wrap: wrap;
                    justify-content: center;
                }

                .modal-content {
                    margin: 20px;
                    width: calc(100% - 40px);
                }
            }

            @media (max-width: 480px) {
                .stats-grid {
                    grid-template-columns: 1fr;
                }

                .order-header {
                    flex-direction: column;
                    gap: 10px;
                    align-items: flex-start;
                }
            }

            /* Loading states */
            .loading {
                position: relative;
                overflow: hidden;
            }

            .loading::after {
                content: '';
                position: absolute;
                top: 0;
                left: -100%;
                width: 100%;
                height: 100%;
                background: linear-gradient(90deg, transparent, rgba(255,255,255,0.4), transparent);
                animation: shimmer 1.5s infinite;
            }

            @keyframes shimmer {
                0% { left: -100%; }
                100% { left: 100%; }
            }

            /* Voice command indicator */
            .voice-indicator {
                position: fixed;
                bottom: 20px;
                left: 20px;
                background: var(--primary-color);
                color: white;
                padding: 15px;
                border-radius: 50%;
                cursor: pointer;
                transition: var(--transition);
                box-shadow: var(--shadow);
                z-index: 100;
            }

            .voice-indicator:hover {
                transform: scale(1.1);
                box-shadow: 0 8px 25px rgba(76, 175, 80, 0.3);
            }

            .voice-indicator.listening {
                animation: pulse-listening 1s infinite;
                background: var(--error-color);
            }

            @keyframes pulse-listening {
                0%, 100% { transform: scale(1); }
                50% { transform: scale(1.2); }
            }

            /* Customizable layout */
            .layout-grid {
                transition: var(--transition);
            }

            .layout-single {
                grid-template-columns: 1fr !important;
            }

            .layout-triple {
                grid-template-columns: 1fr 1fr 1fr !important;
            }

            /* Accessibility improvements */
            .focus-visible {
                outline: 3px solid var(--primary-color);
                outline-offset: 2px;
            }

            @media (prefers-reduced-motion: reduce) {
                *, *::before, *::after {
                    animation-duration: 0.01ms !important;
                    animation-iteration-count: 1 !important;
                    transition-duration: 0.01ms !important;
                }
            }
        </style>
    </head>
    <body data-theme="light">
        <!-- Header with controls -->
        <div class="header">
            <div class="header-left">
                <h1><i class="fas fa-microphone"></i> GhostVoice Enhanced Dashboard</h1>
                <p>Advanced staff interface with smart features</p>
            </div>
            <div class="header-controls">
                <button class="theme-toggle" onclick="toggleTheme()" title="Toggle Dark Mode (Alt+T)">
                    <i class="fas fa-moon"></i>
                    <span>Dark Mode</span>
                </button>
                <button class="shortcuts-help" onclick="showShortcuts()" title="Keyboard Shortcuts (?)">
                    <i class="fas fa-keyboard"></i>
                    <span>Shortcuts</span>
                </button>
                <select id="layoutSelect" onchange="changeLayout()" class="form-control" style="width: auto;">
                    <option value="double">2 Column</option>
                    <option value="single">1 Column</option>
                    <option value="triple">3 Column</option>
                </select>
            </div>
        </div>

        <!-- Main Dashboard -->
        <div class="dashboard layout-grid" id="mainDashboard">
            <!-- QR Code Generation Panel -->
            <div class="panel" id="qrPanel">
                <h3><i class="fas fa-qrcode"></i> QR Code Generator</h3>
                
                <div class="qr-generator">
                    <div class="form-group">
                        <label for="locationId">Location ID</label>
                        <input type="text" id="locationId" class="form-control" placeholder="e.g., store_001" value="demo_location">
                    </div>
                    
                    <div class="form-group">
                        <label for="stationType">Station Type</label>
                        <select id="stationType" class="form-control">
                            <option value="register">Register</option>
                            <option value="table">Table</option>
                            <option value="kiosk">Kiosk</option>
                            <option value="drive_thru">Drive-Thru</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label for="stationId">Station ID</label>
                        <input type="text" id="stationId" class="form-control" placeholder="e.g., reg_01" value="demo_station">
                    </div>
                    
                    <button onclick="generateQR()" class="btn btn-primary" title="Generate QR Code (Ctrl+G)">
                        <i class="fas fa-plus-circle"></i>
                        Generate QR Code
                    </button>
                </div>
                
                <div id="qrDisplay" class="qr-display" style="display: none;">
                    <h4>✅ QR Code Generated</h4>
                    <img id="qrCodeImg" class="qr-code-img" alt="QR Code">
                    <p><strong>QR ID:</strong> <span id="qrId"></span></p>
                    <div style="margin-top: 15px;">
                        <button onclick="printQR()" class="btn btn-secondary" title="Print QR Code (Ctrl+P)">
                            <i class="fas fa-print"></i>
                            Print
                        </button>
                        <button onclick="downloadQR()" class="btn btn-warning" title="Download QR Code (Ctrl+D)">
                            <i class="fas fa-download"></i>
                            Download
                        </button>
                    </div>
                </div>
            </div>

            <!-- Statistics Panel -->
            <div class="panel" id="statsPanel">
                <h3><i class="fas fa-chart-line"></i> Real-Time Statistics</h3>
                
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
                        <div class="stat-value" id="avgWaitTime">0s</div>
                        <div class="stat-label">Avg Wait Time</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="successRate">0%</div>
                        <div class="stat-label">Success Rate</div>
                    </div>
                </div>
                
                <div style="margin-top: 20px;">
                    <button onclick="refreshStats()" class="btn btn-primary" title="Refresh Stats (F5)">
                        <i class="fas fa-sync-alt"></i>
                        Refresh Data
                    </button>
                    <button onclick="exportStats()" class="btn btn-secondary" title="Export Stats (Ctrl+E)">
                        <i class="fas fa-file-export"></i>
                        Export
                    </button>
                </div>
            </div>

            <!-- Active Orders Panel -->
            <div class="panel" id="ordersPanel" style="grid-column: 1 / -1;">
                <h3><i class="fas fa-list-ul"></i> Active Voice Orders</h3>
                
                <div class="order-list" id="ordersList">
                    <div style="text-align: center; color: #666; padding: 40px;">
                        <i class="fas fa-phone fa-3x" style="opacity: 0.3; margin-bottom: 15px;"></i>
                        <p>No active orders</p>
                    </div>
                </div>
                
                <div style="margin-top: 20px; display: flex; gap: 10px; flex-wrap: wrap;">
                    <button onclick="refreshOrders()" class="btn btn-primary" title="Refresh Orders (Ctrl+R)">
                        <i class="fas fa-sync-alt"></i>
                        Refresh Orders
                    </button>
                    <button onclick="clearCompleted()" class="btn btn-warning" title="Clear Completed (Ctrl+C)">
                        <i class="fas fa-check-circle"></i>
                        Clear Completed
                    </button>
                    <button onclick="emergencyStop()" class="btn" style="background: var(--error-color); color: white;" title="Emergency Stop (Ctrl+Shift+X)">
                        <i class="fas fa-stop-circle"></i>
                        Emergency Stop
                    </button>
                </div>
            </div>
        </div>

        <!-- Voice Command Indicator -->
        <div class="voice-indicator" onclick="toggleVoiceCommands()" title="Voice Commands (Ctrl+Space)">
            <i class="fas fa-microphone" id="voiceIcon"></i>
        </div>

        <!-- Keyboard Shortcuts Modal -->
        <div id="shortcutsModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h2><i class="fas fa-keyboard"></i> Keyboard Shortcuts</h2>
                    <button class="close-modal" onclick="hideShortcuts()">&times;</button>
                </div>
                
                <div class="shortcut-list">
                    <div class="shortcut-item">
                        <span>Generate QR Code</span>
                        <span class="shortcut-key">Ctrl + G</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Refresh Stats</span>
                        <span class="shortcut-key">F5</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Refresh Orders</span>
                        <span class="shortcut-key">Ctrl + R</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Toggle Dark Mode</span>
                        <span class="shortcut-key">Alt + T</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Print QR Code</span>
                        <span class="shortcut-key">Ctrl + P</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Download QR Code</span>
                        <span class="shortcut-key">Ctrl + D</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Export Statistics</span>
                        <span class="shortcut-key">Ctrl + E</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Voice Commands</span>
                        <span class="shortcut-key">Ctrl + Space</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Emergency Stop</span>
                        <span class="shortcut-key">Ctrl + Shift + X</span>
                    </div>
                    <div class="shortcut-item">
                        <span>Show Shortcuts</span>
                        <span class="shortcut-key">?</span>
                    </div>
                </div>
            </div>
        </div>

        <!-- Notification Container -->
        <div id="notificationContainer"></div>

        <script>
            // Global variables
            let currentTheme = localStorage.getItem('ghostvoice-theme') || 'light';
            let voiceCommandsActive = false;
            let refreshInterval;

            // Initialize dashboard
            document.addEventListener('DOMContentLoaded', function() {
                initializeDashboard();
                setupKeyboardShortcuts();
                startAutoRefresh();
                applyStoredLayout();
            });

            function initializeDashboard() {
                // Apply stored theme
                document.body.setAttribute('data-theme', currentTheme);
                updateThemeButton();
                
                // Load initial data
                refreshStats();
                refreshOrders();
                
                // Setup accessibility
                setupAccessibility();
                
                showNotification('Dashboard loaded successfully!', 'success');
            }

            // Theme management
            function toggleTheme() {
                currentTheme = currentTheme === 'light' ? 'dark' : 'light';
                document.body.setAttribute('data-theme', currentTheme);
                localStorage.setItem('ghostvoice-theme', currentTheme);
                updateThemeButton();
                showNotification(`Switched to ${currentTheme} mode`, 'success');
            }

            function updateThemeButton() {
                const button = document.querySelector('.theme-toggle');
                const icon = button.querySelector('i');
                const text = button.querySelector('span');
                
                if (currentTheme === 'dark') {
                    icon.className = 'fas fa-sun';
                    text.textContent = 'Light Mode';
                } else {
                    icon.className = 'fas fa-moon';
                    text.textContent = 'Dark Mode';
                }
            }

            // Layout management
            function changeLayout() {
                const layout = document.getElementById('layoutSelect').value;
                const dashboard = document.getElementById('mainDashboard');
                
                dashboard.className = 'dashboard layout-grid layout-' + layout;
                localStorage.setItem('ghostvoice-layout', layout);
                
                showNotification(`Layout changed to ${layout} column`, 'success');
            }

            function applyStoredLayout() {
                const storedLayout = localStorage.getItem('ghostvoice-layout');
                if (storedLayout) {
                    document.getElementById('layoutSelect').value = storedLayout;
                    changeLayout();
                }
            }

            // QR Code generation
            async function generateQR() {
                const locationId = document.getElementById('locationId').value;
                const stationType = document.getElementById('stationType').value;
                const stationId = document.getElementById('stationId').value;

                if (!locationId || !stationId) {
                    showNotification('Please fill in all fields', 'error');
                    return;
                }

                try {
                    showLoading('qrPanel', true);
                    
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
                        showNotification('QR Code generated successfully!', 'success');
                    } else {
                        throw new Error(data.detail || 'QR generation failed');
                    }
                } catch (error) {
                    showNotification('Error generating QR code: ' + error.message, 'error');
                } finally {
                    showLoading('qrPanel', false);
                }
            }

            function displayQRCode(data) {
                document.getElementById('qrCodeImg').src = `data:image/png;base64,${data.qr_code_base64}`;
                document.getElementById('qrId').textContent = data.qr_id;
                document.getElementById('qrDisplay').style.display = 'block';
                
                // Store for printing/downloading
                window.currentQRData = data;
            }

            function printQR() {
                if (!window.currentQRData) {
                    showNotification('No QR code to print', 'error');
                    return;
                }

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
                            .instructions { max-width: 400px; margin: 0 auto; text-align: left; }
                        </style>
                    </head>
                    <body>
                        <h1>🎤 Voice Ordering Available</h1>
                        <p>Scan this QR code to order by voice</p>
                        <img src="data:image/png;base64,${window.currentQRData.qr_code_base64}" class="qr-code">
                        <div class="info">
                            <p><strong>QR ID:</strong> ${window.currentQRData.qr_id}</p>
                            <p><strong>Station:</strong> ${document.getElementById('stationType').value} - ${document.getElementById('stationId').value}</p>
                        </div>
                        <div class="instructions">
                            <h3>How to Use:</h3>
                            <ol>
                                <li>Scan QR code with phone camera</li>
                                <li>Enter your phone number</li>
                                <li>Wait for our call (usually within 30 seconds)</li>
                                <li>Place your order by voice</li>
                                <li>Pick up when ready!</li>
                            </ol>
                        </div>
                    </body>
                    </html>
                `);
                printWindow.document.close();
                printWindow.print();
            }

            function downloadQR() {
                if (!window.currentQRData) {
                    showNotification('No QR code to download', 'error');
                    return;
                }

                const link = document.createElement('a');
                link.href = `data:image/png;base64,${window.currentQRData.qr_code_base64}`;
                link.download = `qr-code-${window.currentQRData.qr_id}.png`;
                link.click();
                
                showNotification('QR code downloaded', 'success');
            }

            // Statistics management
            async function refreshStats() {
                try {
                    showLoading('statsPanel', true);
                    
                    // Simulate API call
                    await new Promise(resolve => setTimeout(resolve, 500));
                    
                    // Update with demo data
                    document.getElementById('activeCalls').textContent = Math.floor(Math.random() * 10) + 1;
                    document.getElementById('completedToday').textContent = Math.floor(Math.random() * 100) + 50;
                    document.getElementById('avgWaitTime').textContent = Math.floor(Math.random() * 30) + 15 + 's';
                    document.getElementById('successRate').textContent = Math.floor(Math.random() * 10) + 90 + '%';
                    
                } catch (error) {
                    showNotification('Error refreshing stats: ' + error.message, 'error');
                } finally {
                    showLoading('statsPanel', false);
                }
            }

            async function exportStats() {
                try {
                    const stats = {
                        timestamp: new Date().toISOString(),
                        activeCalls: document.getElementById('activeCalls').textContent,
                        completedToday: document.getElementById('completedToday').textContent,
                        avgWaitTime: document.getElementById('avgWaitTime').textContent,
                        successRate: document.getElementById('successRate').textContent
                    };
                    
                    const blob = new Blob([JSON.stringify(stats, null, 2)], { type: 'application/json' });
                    const url = URL.createObjectURL(blob);
                    const link = document.createElement('a');
                    link.href = url;
                    link.download = `ghostvoice-stats-${new Date().toISOString().split('T')[0]}.json`;
                    link.click();
                    URL.revokeObjectURL(url);
                    
                    showNotification('Statistics exported successfully', 'success');
                } catch (error) {
                    showNotification('Error exporting stats: ' + error.message, 'error');
                }
            }

            // Orders management
            async function refreshOrders() {
                try {
                    showLoading('ordersPanel', true);
                    
                    // Simulate API call
                    await new Promise(resolve => setTimeout(resolve, 300));
                    
                    // Generate demo orders
                    const demoOrders = generateDemoOrders();
                    displayOrders(demoOrders);
                    
                } catch (error) {
                    showNotification('Error refreshing orders: ' + error.message, 'error');
                } finally {
                    showLoading('ordersPanel', false);
                }
            }

            function generateDemoOrders() {
                const statuses = ['calling', 'connected', 'completed'];
                const orders = [];
                
                for (let i = 0; i < Math.floor(Math.random() * 5) + 1; i++) {
                    orders.push({
                        id: `order_${i + 1}`,
                        customer: `Customer ${i + 1}`,
                        phone: `+1234567${String(i).padStart(3, '0')}`,
                        status: statuses[Math.floor(Math.random() * statuses.length)],
                        duration: Math.floor(Math.random() * 300) + 30,
                        items: ['Classic Burger', 'Medium Fries', 'Large Coke']
                    });
                }
                
                return orders;
            }

            function displayOrders(orders) {
                const ordersList = document.getElementById('ordersList');
                
                if (orders.length === 0) {
                    ordersList.innerHTML = `
                        <div style="text-align: center; color: #666; padding: 40px;">
                            <i class="fas fa-phone fa-3x" style="opacity: 0.3; margin-bottom: 15px;"></i>
                            <p>No active orders</p>
                        </div>
                    `;
                    return;
                }
                
                ordersList.innerHTML = orders.map(order => `
                    <div class="order-item">
                        <div class="order-header">
                            <div>
                                <strong>${order.customer}</strong>
                                <br>
                                <small>${order.phone}</small>
                            </div>
                            <span class="order-status status-${order.status}">${order.status}</span>
                        </div>
                        <div>
                            <strong>Duration:</strong> ${Math.floor(order.duration / 60)}:${(order.duration % 60).toString().padStart(2, '0')}
                        </div>
                        <div>
                            <strong>Items:</strong> ${order.items.join(', ')}
                        </div>
                    </div>
                `).join('');
            }

            function clearCompleted() {
                showNotification('Completed orders cleared', 'success');
                refreshOrders();
            }

            function emergencyStop() {
                if (confirm('Are you sure you want to initiate emergency stop? This will halt all active voice calls.')) {
                    showNotification('Emergency stop initiated - All calls terminated', 'warning');
                    // Clear all orders
                    document.getElementById('ordersList').innerHTML = `
                        <div style="text-align: center; color: #f44336; padding: 40px;">
                            <i class="fas fa-stop-circle fa-3x" style="margin-bottom: 15px;"></i>
                            <p><strong>EMERGENCY STOP ACTIVATED</strong></p>
                            <p>All voice calls have been terminated</p>
                        </div>
                    `;
                }
            }

            // Voice commands
            function toggleVoiceCommands() {
                voiceCommandsActive = !voiceCommandsActive;
                const indicator = document.querySelector('.voice-indicator');
                const icon = document.getElementById('voiceIcon');
                
                if (voiceCommandsActive) {
                    indicator.classList.add('listening');
                    icon.className = 'fas fa-microphone-slash';
                    showNotification('Voice commands activated - Say "Generate QR", "Refresh stats", etc.', 'success');
                    startVoiceRecognition();
                } else {
                    indicator.classList.remove('listening');
                    icon.className = 'fas fa-microphone';
                    showNotification('Voice commands deactivated', 'warning');
                    stopVoiceRecognition();
                }
            }

            function startVoiceRecognition() {
                // Voice recognition would be implemented here
                // For demo, we'll simulate voice commands
                setTimeout(() => {
                    if (voiceCommandsActive) {
                        showNotification('Voice command: "Refresh stats" recognized', 'success');
                        refreshStats();
                    }
                }, 3000);
            }

            function stopVoiceRecognition() {
                // Stop voice recognition
            }

            // Keyboard shortcuts
            function setupKeyboardShortcuts() {
                document.addEventListener('keydown', function(e) {
                    // Prevent shortcuts when typing in inputs
                    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT' || e.target.tagName === 'TEXTAREA') {
                        return;
                    }
                    
                    if (e.ctrlKey && e.key === 'g') {
                        e.preventDefault();
                        generateQR();
                    } else if (e.key === 'F5') {
                        e.preventDefault();
                        refreshStats();
                    } else if (e.ctrlKey && e.key === 'r') {
                        e.preventDefault();
                        refreshOrders();
                    } else if (e.altKey && e.key === 't') {
                        e.preventDefault();
                        toggleTheme();
                    } else if (e.ctrlKey && e.key === 'p') {
                        e.preventDefault();
                        printQR();
                    } else if (e.ctrlKey && e.key === 'd') {
                        e.preventDefault();
                        downloadQR();
                    } else if (e.ctrlKey && e.key === 'e') {
                        e.preventDefault();
                        exportStats();
                    } else if (e.ctrlKey && e.key === ' ') {
                        e.preventDefault();
                        toggleVoiceCommands();
                    } else if (e.ctrlKey && e.shiftKey && e.key === 'X') {
                        e.preventDefault();
                        emergencyStop();
                    } else if (e.key === '?') {
                        e.preventDefault();
                        showShortcuts();
                    }
                });
            }

            // Modal management
            function showShortcuts() {
                document.getElementById('shortcutsModal').classList.add('show');
            }

            function hideShortcuts() {
                document.getElementById('shortcutsModal').classList.remove('show');
            }

            // Notification system
            function showNotification(message, type = 'success') {
                const container = document.getElementById('notificationContainer');
                const notification = document.createElement('div');
                notification.className = `notification ${type}`;
                notification.innerHTML = `
                    <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
                    ${message}
                `;
                
                container.appendChild(notification);
                
                // Show notification
                setTimeout(() => notification.classList.add('show'), 100);
                
                // Hide notification
                setTimeout(() => {
                    notification.classList.remove('show');
                    setTimeout(() => container.removeChild(notification), 300);
                }, 4000);
            }

            // Loading states
            function showLoading(panelId, show) {
                const panel = document.getElementById(panelId);
                if (show) {
                    panel.classList.add('loading');
                } else {
                    panel.classList.remove('loading');
                }
            }

            // Auto-refresh
            function startAutoRefresh() {
                refreshInterval = setInterval(() => {
                    refreshStats();
                    refreshOrders();
                }, 30000); // Refresh every 30 seconds
            }

            // Accessibility
            function setupAccessibility() {
                // Add focus indicators for keyboard navigation
                document.addEventListener('keydown', function(e) {
                    if (e.key === 'Tab') {
                        document.body.classList.add('keyboard-nav');
                    }
                });
                
                document.addEventListener('mousedown', function() {
                    document.body.classList.remove('keyboard-nav');
                });
            }

            // Cleanup
            window.addEventListener('beforeunload', function() {
                if (refreshInterval) {
                    clearInterval(refreshInterval);
                }
            });

            // Close modal when clicking outside
            document.getElementById('shortcutsModal').addEventListener('click', function(e) {
                if (e.target === this) {
                    hideShortcuts();
                }
            });
        </script>
    </body>
    </html>
    """

def get_mobile_responsive_css() -> str:
    """Get additional CSS for mobile responsiveness"""
    return """
    /* Advanced mobile responsiveness */
    @media (max-width: 1024px) {
        .header-controls {
            flex-wrap: wrap;
            gap: 10px;
        }
        
        .stats-grid {
            grid-template-columns: repeat(2, 1fr);
        }
    }

    @media (max-width: 768px) {
        .dashboard {
            grid-template-columns: 1fr;
            padding: 10px;
        }
        
        .header {
            padding: 15px;
        }
        
        .panel {
            padding: 20px;
        }
        
        .stats-grid {
            grid-template-columns: 1fr 1fr;
            gap: 10px;
        }
        
        .stat-card {
            padding: 15px;
        }
        
        .stat-value {
            font-size: 24px;
        }
    }

    @media (max-width: 480px) {
        .header {
            text-align: center;
        }
        
        .header h1 {
            font-size: 20px;
        }
        
        .stats-grid {
            grid-template-columns: 1fr;
        }
        
        .order-header {
            flex-direction: column;
            align-items: flex-start;
            gap: 10px;
        }
        
        .btn {
            width: 100%;
            justify-content: center;
        }
        
        .form-control {
            font-size: 16px; /* Prevents zoom on iOS */
        }
    }
    """

# Export functions for integration
__all__ = ['get_enhanced_staff_dashboard_html', 'get_mobile_responsive_css']