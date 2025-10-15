# 🎤 GhostVoice Drive-Thru AI Assistant

Transform your existing GhostVoice system into a complete AI-powered drive-thru ordering solution! This system provides ultra-low latency voice processing, intelligent order management, POS integration, and real-time analytics specifically designed for restaurant drive-thru operations.

## 🌟 Features

### 🗣️ **Advanced Voice Processing**
- **Ultra-low latency**: <350ms end-to-end response time
- **Barge-in support**: Customers can interrupt the AI naturally
- **Noise suppression**: Optimized for drive-thru environments
- **Multi-language support**: Automatic language detection and switching

### 🍔 **Smart Order Management**
- **Natural conversation flow**: Slot-filling with contextual clarifications
- **Menu integration**: Real-time pricing, modifiers, and availability
- **Intelligent upselling**: Context-aware suggestions with high conversion
- **Order validation**: Automatic error checking and staff alerts

### 🏪 **POS System Integration**
- **Universal adapters**: Toast, Square, Aloha, and custom POS systems
- **Real-time sync**: Orders flow directly to kitchen display systems
- **Staff overrides**: Complete control with audit trails
- **Payment processing**: Secure integration with existing payment flows

### 📊 **Production Monitoring**
- **Real-time metrics**: Order accuracy, handle time, completion rates
- **Staff dashboard**: Live order monitoring with intervention capabilities
- **Analytics engine**: Daily reports, trends, and performance insights
- **Alert system**: Automatic escalation for quality or technical issues

### 🔧 **Enterprise Ready**
- **Scalable architecture**: Multi-lane support with load balancing
- **High availability**: Redundancy and failover mechanisms
- **Security focused**: API security, data encryption, audit logging
- **Easy deployment**: Docker, cloud, or on-premise options

## 🚀 Quick Start

### 1. **Installation**

```bash
# Clone or ensure you're in the GhostVoice_OrderHandler directory
cd GhostVoice_OrderHandler

# Install dependencies
pip install -r requirements_drive_thru.txt

# Run the setup script
python setup_drive_thru.py
```

### 2. **Try the Demo**

Visit `http://localhost:8000/demo` and try these sample orders:
- "I'll take a classic burger with american cheese"
- "make it a combo" 
- "and a medium sprite"
- "that's it"
- "yes sounds good"

### 3. **Monitor Operations**

- **Dashboard**: `http://localhost:8000/dashboard` - Real-time metrics
- **Menu API**: `http://localhost:8001/` - Menu management
- **Analytics**: `http://localhost:8000/analytics/daily/2024-10-15` - Reports

## 📁 System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Drive-Thru    │    │   Edge Audio    │    │  Main AI        │
│   Intercom      │◄──►│   Gateway       │◄──►│  Orchestrator   │
│   Hardware      │    │   (Raspberry    │    │  (FastAPI)      │
└─────────────────┘    │    Pi/Mini PC)  │    └─────────────────┘
                       └─────────────────┘             │
                                                      │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│     Menu &      │    │   POS System    │    │   Monitoring    │
│  Pricing API    │◄──►│  Integration    │◄──►│   & Analytics   │
│   (FastAPI)     │    │ (Toast/Square)  │    │   Dashboard     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🔧 Core Components

### **1. Menu & Pricing API** (`menu_api.py`)
- Complete restaurant menu with categories, modifiers, combos
- Real-time pricing calculations including tax and discounts
- Upsell rule engine with conversion optimization
- Inventory and availability management

```python
# Example: Get menu items
GET /items?query="burger"

# Example: Calculate order total
POST /pricing/quote
{
  "lines": [
    {"sku": "BGR_CL", "qty": 1, "mods": [{"group_id": "CHEESE", "option_ids": ["AMER"]}]}
  ]
}
```

### **2. Dialog Management** (`drive_thru_dialog.py`)
- Context-aware conversation flow optimized for drive-thru speed
- Intelligent slot-filling for menu items and modifiers
- Barge-in handling and natural interruption support
- Multi-attempt clarification with automatic staff escalation

```python
# Example: Process customer input
dialog_manager = DriveThruDialogManager()
response, metadata = await dialog_manager.process_customer_input(
    session_id="lane_1_001", 
    customer_input="I'll take a burger with cheese",
    confidence=0.89
)
```

### **3. POS Integration** (`pos_integration.py`)
- Universal adapter pattern for any POS system
- Mock adapter for testing, production adapters for Toast, Square, etc.
- Order lifecycle management: draft → confirmed → kitchen → completed
- Staff override capabilities with full audit trails

```python
# Example: Create POS order
pos_manager = POSManager("toast", config)
order = await pos_manager.create_drive_thru_order(cart_data, customer_info, "lane_1")
await pos_manager.finalize_order(order.id)  # Send to kitchen
```

### **4. Order Management** (`order_management.py`)
- Complete order lifecycle with validation and quality checks
- Staff alert system for intervention scenarios
- Real-time order modification and cancellation support
- Integration with monitoring for performance tracking

### **5. Edge Audio Gateway** (`edge_audio_gateway.py`)
- Ultra-low latency audio bridge for intercom hardware
- Noise suppression and automatic gain control
- WebSocket streaming with sub-20ms frame processing
- Production-ready for Raspberry Pi or mini-PC deployment

### **6. Production Monitoring** (`restaurant_monitoring.py`)
- Real-time metrics: completion rates, order times, quality scores
- Staff dashboard with live order tracking
- Advanced analytics: daily reports, trends, performance insights
- Alert system with configurable thresholds

### **7. Main Integration** (`drive_thru_main.py`)
- FastAPI application coordinating all components
- WebSocket endpoints for real-time audio and data
- REST API for staff dashboard and management functions
- Built-in demo interface for testing and demonstrations

## 🔌 Production Integration

### **Hardware Setup**

1. **Edge Gateway Deployment**:
   ```bash
   # On Raspberry Pi or mini-PC at the drive-thru lane
   export GHOSTVOICE_WS_URL="wss://your-server.com/ws/drive_thru"
   export LANE_ID="lane_1"
   export AUDIO_DEVICE_IN="2"  # USB audio interface input
   export AUDIO_DEVICE_OUT="2" # USB audio interface output
   python edge_audio_gateway.py
   ```

2. **Intercom Integration**:
   - Connect USB audio interface to intercom base station
   - Wire line-in/line-out to intercom audio path
   - Configure audio levels and noise suppression

### **POS System Integration**

```python
# Toast POS Example
pos_config = {
    "api_key": "your_toast_api_key",
    "restaurant_guid": "your_restaurant_guid",
    "location_guid": "your_location_guid"
}
pos_manager = POSManager("toast", pos_config)

# Square POS Example  
pos_config = {
    "access_token": "your_square_access_token",
    "application_id": "your_app_id",
    "location_id": "your_location_id",
    "environment": "production"  # or "sandbox"
}
pos_manager = POSManager("square", pos_config)
```

### **Voice Provider Integration**

```python
# Add to your existing GhostVoice configuration
voice_config = {
    "stt_provider": "deepgram",  # or "openai"
    "tts_provider": "elevenlabs", # or "openai"
    "voice_id": "your_selected_voice_id",
    "model": "nova-2-drive-thru"  # optimized for automotive
}
```

## 📊 Metrics & Analytics

### **Real-Time Dashboard**
- **Active Orders**: Live view of all lanes with order progress
- **Performance Metrics**: P95 response time, completion rates, quality scores
- **Staff Alerts**: Immediate notification of issues requiring intervention
- **Revenue Tracking**: Real-time sales, average order value, upsell conversion

### **Daily Operations Report**
```json
{
  "date": "2024-10-15",
  "summary": {
    "total_orders": 247,
    "completion_rate": 0.94,
    "total_revenue": 2847.33,
    "avg_order_value": 11.53
  },
  "timing_analysis": {
    "avg_order_time": 127.4,
    "p95_order_time": 218.7,
    "fastest_order": 45.2
  },
  "quality_metrics": {
    "avg_confidence": 0.87,
    "staff_interventions": 12,
    "upsell_conversion_rate": 0.34
  }
}
```

## 🛡️ Production Considerations

### **Security**
- API authentication and rate limiting
- Audio data encryption in transit
- PCI compliance for payment processing
- Staff access controls and audit logging

### **Reliability**
- Multi-instance deployment with load balancing
- Automatic failover to staff for technical issues
- Queue management for high-traffic periods
- Graceful degradation during system maintenance

### **Scalability**
- Horizontal scaling across multiple lanes
- Cloud deployment with auto-scaling
- CDN integration for global edge processing
- Database optimization for high-throughput analytics

## 🔧 Customization

### **Menu Configuration**
Edit `menu_api.py` to customize:
- Menu items, categories, and pricing
- Modifier groups and options
- Combo deals and upsell rules
- Tax rates and discount policies

### **Dialog Prompts**
Modify `drive_thru_dialog.py` to adjust:
- Greeting and conversation style
- Clarification strategies
- Upselling approach and timing
- Confirmation and completion flow

### **Business Rules**
Configure in `order_management.py`:
- Order validation rules
- Staff escalation triggers
- Quality thresholds and alerts
- Performance optimization settings

## 📞 Support & Integration

### **Professional Services**
- **System Integration**: Complete setup with your existing infrastructure
- **Custom Development**: POS adapters, voice optimizations, workflow customizations
- **Training & Support**: Staff training, ongoing maintenance, 24/7 monitoring
- **Performance Optimization**: Voice tuning, latency optimization, conversion improvement

### **API Documentation**
- **WebSocket Protocol**: Real-time audio and order data streaming
- **REST API Reference**: Complete endpoint documentation with examples
- **POS Adapter SDK**: Framework for custom POS system integrations
- **Analytics API**: Programmatic access to all metrics and reports

## 🚀 Getting Started with Production

1. **Assessment**: Evaluate your current drive-thru setup and requirements
2. **Pilot**: Deploy on one lane with comprehensive testing
3. **Integration**: Connect to your POS and payment systems
4. **Training**: Staff onboarding and operational procedures
5. **Scale**: Roll out to additional lanes and locations
6. **Optimize**: Continuous monitoring and performance improvement

Ready to revolutionize your drive-thru operations with AI? Let's transform how your customers order! 🚗🤖

---

**Built with ❤️ for the restaurant industry using the powerful GhostVoice platform.**