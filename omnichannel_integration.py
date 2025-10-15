"""
Omnichannel Integration Hub for GhostVoice
Mobile app deep linking, social media ordering, WhatsApp Business, and smart watch capabilities
"""

import asyncio
import json
import logging
import time
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import urllib.parse
import base64
import hmac
import qrcode
from io import BytesIO
import aiohttp
import jwt

logger = logging.getLogger(__name__)

# ================================
# OMNICHANNEL DATA MODELS
# ================================

class ChannelType(Enum):
    MOBILE_APP = "mobile_app"
    WHATSAPP = "whatsapp"
    FACEBOOK_MESSENGER = "facebook_messenger"
    INSTAGRAM_DM = "instagram_dm"
    TWITTER_DM = "twitter_dm"
    SMART_WATCH = "smart_watch"
    VOICE_ASSISTANT = "voice_assistant"
    WEB_WIDGET = "web_widget"
    SMS = "sms"
    EMAIL = "email"

class IntegrationStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    ERROR = "error"
    MAINTENANCE = "maintenance"

class MessageType(Enum):
    ORDER_INITIATION = "order_initiation"
    MENU_REQUEST = "menu_request"
    ORDER_UPDATE = "order_update"
    PAYMENT_REQUEST = "payment_request"
    ORDER_STATUS = "order_status"
    CUSTOMER_SUPPORT = "customer_support"
    PROMOTIONAL = "promotional"

@dataclass
class ChannelConfig:
    """Configuration for specific channel integration"""
    channel_type: ChannelType
    api_key: Optional[str] = None
    webhook_url: Optional[str] = None
    auth_token: Optional[str] = None
    settings: Dict[str, Any] = field(default_factory=dict)
    rate_limits: Dict[str, int] = field(default_factory=dict)
    enabled: bool = True
    last_health_check: Optional[datetime] = None
    health_status: str = "unknown"

@dataclass
class DeepLink:
    """Deep link configuration for mobile app integration"""
    link_id: str
    scheme: str  # e.g., "ghostvoice"
    host: str    # e.g., "order"
    path: str    # e.g., "/restaurant/123"
    parameters: Dict[str, str] = field(default_factory=dict)
    expiry: Optional[datetime] = None
    usage_count: int = 0
    max_uses: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.now)

@dataclass
class OmnichannelMessage:
    """Universal message format for all channels"""
    message_id: str
    channel_type: ChannelType
    message_type: MessageType
    sender_id: str
    content: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    reply_to: Optional[str] = None
    thread_id: Optional[str] = None

@dataclass
class ChannelSession:
    """Session tracking across channels"""
    session_id: str
    customer_id: str
    channel_type: ChannelType
    channel_user_id: str
    started_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    context: Dict[str, Any] = field(default_factory=dict)
    order_id: Optional[str] = None
    status: str = "active"

# ================================
# MOBILE APP DEEP LINKING
# ================================

class MobileDeepLinkManager:
    """Manage mobile app deep links and universal links"""
    
    def __init__(self, app_scheme: str = "ghostvoice", domain: str = "ghostvoice.app"):
        self.app_scheme = app_scheme
        self.domain = domain
        self.deep_links: Dict[str, DeepLink] = {}
        self.universal_links: Dict[str, Dict[str, Any]] = {}
        
    def create_order_deep_link(self, 
                              restaurant_id: str,
                              table_number: Optional[str] = None,
                              promo_code: Optional[str] = None,
                              expires_in_minutes: int = 60) -> DeepLink:
        """Create deep link for mobile app ordering"""
        
        link_id = f"order_{restaurant_id}_{int(time.time())}_{secrets.token_hex(4)}"
        
        parameters = {
            "restaurant_id": restaurant_id,
            "source": "deep_link",
            "link_id": link_id
        }
        
        if table_number:
            parameters["table"] = table_number
        if promo_code:
            parameters["promo"] = promo_code
        
        deep_link = DeepLink(
            link_id=link_id,
            scheme=self.app_scheme,
            host="order",
            path=f"/restaurant/{restaurant_id}",
            parameters=parameters,
            expiry=datetime.now() + timedelta(minutes=expires_in_minutes),
            max_uses=10  # Prevent abuse
        )
        
        self.deep_links[link_id] = deep_link
        return deep_link
    
    def create_universal_link(self, deep_link: DeepLink) -> str:
        """Create universal link (HTTPS) that falls back to app store if app not installed"""
        
        # Encode parameters
        params = urllib.parse.urlencode(deep_link.parameters)
        
        # Create universal link
        universal_url = f"https://{self.domain}{deep_link.path}?{params}"
        
        # Store mapping
        self.universal_links[deep_link.link_id] = {
            "universal_url": universal_url,
            "deep_link": deep_link,
            "fallback_url": f"https://{self.domain}/download?ref={deep_link.link_id}"
        }
        
        return universal_url
    
    def create_app_clip_config(self, deep_link: DeepLink) -> Dict[str, Any]:
        """Create iOS App Clip configuration"""
        return {
            "appClipURL": self.create_universal_link(deep_link),
            "title": "Order with GhostVoice",
            "subtitle": "Quick voice ordering without downloading the full app",
            "imageURL": f"https://{self.domain}/assets/app-clip-image.png",
            "action": {
                "type": "ORDER",
                "parameters": deep_link.parameters
            }
        }
    
    def create_android_instant_app_config(self, deep_link: DeepLink) -> Dict[str, Any]:
        """Create Android Instant App configuration"""
        return {
            "instantAppURL": self.create_universal_link(deep_link),
            "package": "com.ghostvoice.ordering",
            "minSdkVersion": 21,
            "features": ["voice_ordering", "quick_payment"],
            "permissions": ["RECORD_AUDIO", "INTERNET"],
            "entryPoint": {
                "activity": "com.ghostvoice.ordering.QuickOrderActivity",
                "extras": deep_link.parameters
            }
        }
    
    def generate_qr_with_deep_link(self, deep_link: DeepLink) -> bytes:
        """Generate QR code containing universal link"""
        
        universal_url = self.create_universal_link(deep_link)
        
        # Create QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(universal_url)
        qr.make(fit=True)
        
        # Generate image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to bytes
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()
    
    def validate_deep_link(self, link_id: str) -> Optional[DeepLink]:
        """Validate and track deep link usage"""
        
        if link_id not in self.deep_links:
            return None
        
        deep_link = self.deep_links[link_id]
        
        # Check expiry
        if deep_link.expiry and datetime.now() > deep_link.expiry:
            logger.warning(f"Deep link {link_id} has expired")
            return None
        
        # Check usage limit
        if deep_link.max_uses and deep_link.usage_count >= deep_link.max_uses:
            logger.warning(f"Deep link {link_id} has exceeded usage limit")
            return None
        
        # Track usage
        deep_link.usage_count += 1
        
        logger.info(f"Deep link {link_id} validated, usage: {deep_link.usage_count}")
        return deep_link

# ================================
# WHATSAPP BUSINESS INTEGRATION
# ================================

class WhatsAppBusinessIntegration:
    """WhatsApp Business API integration for voice ordering"""
    
    def __init__(self, access_token: str, phone_number_id: str, webhook_verify_token: str):
        self.access_token = access_token
        self.phone_number_id = phone_number_id
        self.webhook_verify_token = webhook_verify_token
        self.base_url = "https://graph.facebook.com/v18.0"
        self.active_sessions: Dict[str, ChannelSession] = {}
        
    async def send_message(self, to_number: str, message_type: str, content: Dict[str, Any]) -> bool:
        """Send message via WhatsApp Business API"""
        
        url = f"{self.base_url}/{self.phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "to": to_number,
            "type": message_type
        }
        
        # Add content based on message type
        if message_type == "text":
            payload["text"] = {"body": content["text"]}
        elif message_type == "interactive":
            payload["interactive"] = content
        elif message_type == "template":
            payload["template"] = content
        elif message_type == "audio":
            payload["audio"] = content
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        result = await response.json()
                        logger.info(f"WhatsApp message sent successfully: {result}")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"WhatsApp API error: {response.status} - {error_text}")
                        return False
        except Exception as e:
            logger.error(f"WhatsApp send error: {e}")
            return False
    
    async def send_voice_ordering_menu(self, to_number: str, restaurant_id: str) -> bool:
        """Send interactive menu for voice ordering"""
        
        menu_content = {
            "type": "button",
            "header": {
                "type": "text",
                "text": "🎙️ Voice Ordering Available"
            },
            "body": {
                "text": "Order by voice for faster service! Choose your preferred method:"
            },
            "action": {
                "buttons": [
                    {
                        "type": "reply",
                        "reply": {
                            "id": f"voice_call_{restaurant_id}",
                            "title": "📞 Voice Call"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": f"voice_msg_{restaurant_id}",
                            "title": "🎤 Voice Message"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": f"view_menu_{restaurant_id}",
                            "title": "📋 View Menu"
                        }
                    }
                ]
            }
        }
        
        return await self.send_message(to_number, "interactive", menu_content)
    
    async def send_order_status_template(self, to_number: str, order_id: str, status: str, eta: Optional[str] = None) -> bool:
        """Send order status using WhatsApp template"""
        
        template_content = {
            "name": "order_status_update",
            "language": {"code": "en"},
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": order_id},
                        {"type": "text", "text": status},
                        {"type": "text", "text": eta or "calculating..."}
                    ]
                }
            ]
        }
        
        return await self.send_message(to_number, "template", template_content)
    
    async def handle_voice_message(self, voice_message_id: str, from_number: str) -> Dict[str, Any]:
        """Process voice message from WhatsApp"""
        
        # Download voice message
        voice_data = await self._download_media(voice_message_id)
        
        if not voice_data:
            return {"error": "Failed to download voice message"}
        
        # Process with voice recognition (integration with existing voice system)
        # This would integrate with the main GhostVoice processing pipeline
        
        return {
            "status": "processing",
            "message": "Voice order received and being processed",
            "order_id": f"whatsapp_order_{int(time.time())}"
        }
    
    async def _download_media(self, media_id: str) -> Optional[bytes]:
        """Download media from WhatsApp"""
        
        url = f"{self.base_url}/{media_id}"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        
        try:
            async with aiohttp.ClientSession() as session:
                # Get media URL
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        media_info = await response.json()
                        media_url = media_info.get("url")
                        
                        if media_url:
                            # Download actual media
                            async with session.get(media_url, headers=headers) as media_response:
                                if media_response.status == 200:
                                    return await media_response.read()
        except Exception as e:
            logger.error(f"Media download error: {e}")
        
        return None
    
    async def verify_webhook(self, verify_token: str, challenge: str) -> Optional[str]:
        """Verify WhatsApp webhook"""
        if verify_token == self.webhook_verify_token:
            return challenge
        return None
    
    async def process_webhook(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process incoming WhatsApp webhook"""
        
        try:
            entry = webhook_data.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})
            
            # Handle messages
            if "messages" in value:
                for message in value["messages"]:
                    await self._handle_incoming_message(message, value)
            
            # Handle status updates
            if "statuses" in value:
                for status in value["statuses"]:
                    await self._handle_status_update(status)
            
            return {"status": "processed"}
            
        except Exception as e:
            logger.error(f"Webhook processing error: {e}")
            return {"error": str(e)}
    
    async def _handle_incoming_message(self, message: Dict[str, Any], value: Dict[str, Any]):
        """Handle incoming WhatsApp message"""
        
        message_type = message.get("type")
        from_number = message.get("from")
        message_id = message.get("id")
        
        # Create or get session
        session = await self._get_or_create_session(from_number)
        
        if message_type == "text":
            text_content = message.get("text", {}).get("body", "")
            await self._handle_text_message(session, text_content)
            
        elif message_type == "audio":
            audio_id = message.get("audio", {}).get("id")
            await self._handle_audio_message(session, audio_id)
            
        elif message_type == "interactive":
            interactive_data = message.get("interactive", {})
            await self._handle_interactive_message(session, interactive_data)
    
    async def _handle_status_update(self, status: Dict[str, Any]):
        """Handle message status updates"""
        message_id = status.get("id")
        status_type = status.get("status")
        
        logger.info(f"Message {message_id} status: {status_type}")
    
    async def _get_or_create_session(self, phone_number: str) -> ChannelSession:
        """Get or create WhatsApp session"""
        
        if phone_number not in self.active_sessions:
            session = ChannelSession(
                session_id=f"whatsapp_{phone_number}_{int(time.time())}",
                customer_id=phone_number,
                channel_type=ChannelType.WHATSAPP,
                channel_user_id=phone_number
            )
            self.active_sessions[phone_number] = session
        else:
            session = self.active_sessions[phone_number]
            session.last_activity = datetime.now()
        
        return session
    
    async def _handle_text_message(self, session: ChannelSession, text: str):
        """Handle text message"""
        logger.info(f"WhatsApp text message from {session.customer_id}: {text}")
        
        # Process text commands or natural language
        if text.lower().startswith("/order"):
            await self.send_voice_ordering_menu(session.channel_user_id, "default_restaurant")
        elif text.lower().startswith("/menu"):
            # Send menu
            pass
        elif text.lower().startswith("/status"):
            # Send order status
            pass
    
    async def _handle_audio_message(self, session: ChannelSession, audio_id: str):
        """Handle audio message"""
        logger.info(f"WhatsApp audio message from {session.customer_id}: {audio_id}")
        
        result = await self.handle_voice_message(audio_id, session.channel_user_id)
        
        # Send response
        response_text = f"🎙️ Voice order received! Order ID: {result.get('order_id', 'N/A')}"
        await self.send_message(session.channel_user_id, "text", {"text": response_text})
    
    async def _handle_interactive_message(self, session: ChannelSession, interactive_data: Dict[str, Any]):
        """Handle interactive button/list responses"""
        
        button_reply = interactive_data.get("button_reply", {})
        if button_reply:
            button_id = button_reply.get("id", "")
            
            if button_id.startswith("voice_call_"):
                restaurant_id = button_id.replace("voice_call_", "")
                # Initiate voice call ordering
                await self._initiate_voice_call_order(session, restaurant_id)
            elif button_id.startswith("voice_msg_"):
                restaurant_id = button_id.replace("voice_msg_", "")
                # Request voice message
                await self._request_voice_message_order(session, restaurant_id)
            elif button_id.startswith("view_menu_"):
                restaurant_id = button_id.replace("view_menu_", "")
                # Send menu
                await self._send_menu(session, restaurant_id)
    
    async def _initiate_voice_call_order(self, session: ChannelSession, restaurant_id: str):
        """Initiate voice call ordering"""
        response_text = """📞 Voice Call Ordering

I'll call you now for your order! Please:
1. Answer the call within 30 seconds
2. Speak clearly when ordering
3. Confirm your order at the end

Calling now... 📱"""
        
        await self.send_message(session.channel_user_id, "text", {"text": response_text})
        
        # This would integrate with Twilio to initiate the call
        logger.info(f"Initiating voice call to {session.channel_user_id}")
    
    async def _request_voice_message_order(self, session: ChannelSession, restaurant_id: str):
        """Request voice message order"""
        response_text = """🎤 Voice Message Ordering

Please send a voice message with your order! 

Tips:
• Speak clearly and at normal speed
• Include item names and quantities
• Mention any special requests
• We'll confirm your order via text

Send your voice message now! 👇"""
        
        await self.send_message(session.channel_user_id, "text", {"text": response_text})
    
    async def _send_menu(self, session: ChannelSession, restaurant_id: str):
        """Send restaurant menu"""
        # This would fetch the actual menu
        menu_text = """📋 Today's Menu

🍔 Burgers
• Classic Burger - $8.99
• Cheese Burger - $9.99
• Bacon Burger - $11.99

🍟 Sides
• French Fries - $3.99
• Onion Rings - $4.99
• Salad - $5.99

🥤 Drinks
• Soda - $2.99
• Water - $1.99
• Coffee - $2.49

Reply with "voice order" to place your order by voice! 🎙️"""
        
        await self.send_message(session.channel_user_id, "text", {"text": menu_text})

# ================================
# SOCIAL MEDIA INTEGRATION
# ================================

class SocialMediaIntegration:
    """Integration with Facebook Messenger, Instagram DM, Twitter DM"""
    
    def __init__(self):
        self.platforms: Dict[ChannelType, Dict[str, Any]] = {}
        self.message_processors: Dict[ChannelType, Callable] = {}
        
    def register_platform(self, channel_type: ChannelType, config: Dict[str, Any]):
        """Register social media platform"""
        self.platforms[channel_type] = config
        logger.info(f"Registered platform: {channel_type.value}")
    
    async def send_promotional_message(self, 
                                     channel_type: ChannelType,
                                     user_id: str,
                                     content: Dict[str, Any]) -> bool:
        """Send promotional message across social platforms"""
        
        if channel_type not in self.platforms:
            logger.error(f"Platform {channel_type.value} not configured")
            return False
        
        # Platform-specific message formatting
        if channel_type == ChannelType.FACEBOOK_MESSENGER:
            return await self._send_facebook_message(user_id, content)
        elif channel_type == ChannelType.INSTAGRAM_DM:
            return await self._send_instagram_message(user_id, content)
        elif channel_type == ChannelType.TWITTER_DM:
            return await self._send_twitter_message(user_id, content)
        
        return False
    
    async def _send_facebook_message(self, user_id: str, content: Dict[str, Any]) -> bool:
        """Send Facebook Messenger message"""
        # Facebook Messenger API integration
        logger.info(f"Sending Facebook message to {user_id}")
        return True
    
    async def _send_instagram_message(self, user_id: str, content: Dict[str, Any]) -> bool:
        """Send Instagram DM"""
        # Instagram API integration
        logger.info(f"Sending Instagram DM to {user_id}")
        return True
    
    async def _send_twitter_message(self, user_id: str, content: Dict[str, Any]) -> bool:
        """Send Twitter DM"""
        # Twitter API integration
        logger.info(f"Sending Twitter DM to {user_id}")
        return True

# ================================
# SMART WATCH INTEGRATION
# ================================

class SmartWatchIntegration:
    """Integration with smartwatches (Apple Watch, Wear OS, etc.)"""
    
    def __init__(self):
        self.watch_sessions: Dict[str, ChannelSession] = {}
        self.voice_shortcuts: Dict[str, Dict[str, Any]] = {}
        
    def register_voice_shortcuts(self):
        """Register voice shortcuts for smartwatch"""
        
        shortcuts = {
            "order_coffee": {
                "phrase": "Order my usual coffee",
                "action": "quick_order",
                "parameters": {"item": "coffee", "size": "medium", "type": "latte"}
            },
            "order_lunch": {
                "phrase": "Order lunch special",
                "action": "quick_order",
                "parameters": {"item": "lunch_special", "modifications": []}
            },
            "check_order": {
                "phrase": "Check my order status",
                "action": "order_status",
                "parameters": {}
            },
            "cancel_order": {
                "phrase": "Cancel my last order",
                "action": "cancel_order",
                "parameters": {}
            }
        }
        
        self.voice_shortcuts.update(shortcuts)
        logger.info(f"Registered {len(shortcuts)} voice shortcuts for smartwatch")
    
    async def process_watch_order(self, 
                                watch_id: str,
                                user_id: str,
                                voice_command: str,
                                location: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Process order from smartwatch"""
        
        # Create or get session
        session = await self._get_or_create_watch_session(watch_id, user_id)
        
        # Parse voice command
        command_result = await self._parse_watch_command(voice_command, location)
        
        if command_result["action"] == "quick_order":
            return await self._process_quick_order(session, command_result["parameters"])
        elif command_result["action"] == "order_status":
            return await self._get_order_status(session)
        elif command_result["action"] == "cancel_order":
            return await self._cancel_last_order(session)
        else:
            return {"error": "Unknown command", "message": "Please try again"}
    
    async def _get_or_create_watch_session(self, watch_id: str, user_id: str) -> ChannelSession:
        """Get or create smartwatch session"""
        
        session_key = f"{watch_id}_{user_id}"
        
        if session_key not in self.watch_sessions:
            session = ChannelSession(
                session_id=f"watch_{session_key}_{int(time.time())}",
                customer_id=user_id,
                channel_type=ChannelType.SMART_WATCH,
                channel_user_id=watch_id
            )
            self.watch_sessions[session_key] = session
        else:
            session = self.watch_sessions[session_key]
            session.last_activity = datetime.now()
        
        return session
    
    async def _parse_watch_command(self, voice_command: str, location: Optional[Dict[str, float]]) -> Dict[str, Any]:
        """Parse smartwatch voice command"""
        
        # Check for registered shortcuts
        for shortcut_id, shortcut in self.voice_shortcuts.items():
            if shortcut["phrase"].lower() in voice_command.lower():
                return {
                    "action": shortcut["action"],
                    "parameters": shortcut["parameters"],
                    "confidence": 0.9
                }
        
        # Natural language processing for custom orders
        # This would integrate with the main voice processing system
        
        return {
            "action": "custom_order",
            "parameters": {"voice_input": voice_command, "location": location},
            "confidence": 0.7
        }
    
    async def _process_quick_order(self, session: ChannelSession, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Process quick order from smartwatch"""
        
        order_id = f"watch_order_{int(time.time())}"
        
        # Simulate order processing
        logger.info(f"Processing quick order: {parameters}")
        
        return {
            "status": "success",
            "order_id": order_id,
            "message": f"Order placed: {parameters.get('item', 'Unknown item')}",
            "eta": "12-15 minutes",
            "total": "$8.99"
        }
    
    async def _get_order_status(self, session: ChannelSession) -> Dict[str, Any]:
        """Get order status for smartwatch"""
        
        if session.order_id:
            return {
                "status": "preparing",
                "order_id": session.order_id,
                "eta": "8 minutes",
                "message": "Your order is being prepared"
            }
        else:
            return {
                "status": "no_active_order",
                "message": "No active orders found"
            }
    
    async def _cancel_last_order(self, session: ChannelSession) -> Dict[str, Any]:
        """Cancel last order from smartwatch"""
        
        if session.order_id:
            return {
                "status": "cancelled",
                "order_id": session.order_id,
                "message": "Order cancelled successfully",
                "refund_amount": "$8.99"
            }
        else:
            return {
                "status": "no_order_to_cancel",
                "message": "No active orders to cancel"
            }
    
    def create_watch_app_config(self) -> Dict[str, Any]:
        """Create smartwatch app configuration"""
        
        return {
            "app_name": "GhostVoice Order",
            "complications": [
                {
                    "type": "quick_order",
                    "title": "Quick Order",
                    "icon": "microphone",
                    "action": "voice_order"
                },
                {
                    "type": "order_status",
                    "title": "Order Status",
                    "icon": "clock",
                    "action": "check_status"
                }
            ],
            "voice_shortcuts": list(self.voice_shortcuts.keys()),
            "haptic_feedback": {
                "order_confirmed": "success",
                "order_ready": "notification",
                "error": "warning"
            },
            "display_preferences": {
                "always_on": True,
                "font_size": "large",
                "high_contrast": False
            }
        }

# ================================
# OMNICHANNEL HUB MANAGER
# ================================

class OmnichannelHub:
    """Central manager for all omnichannel integrations"""
    
    def __init__(self):
        self.deep_link_manager = MobileDeepLinkManager()
        self.whatsapp_integration = None
        self.social_media_integration = SocialMediaIntegration()
        self.smart_watch_integration = SmartWatchIntegration()
        
        self.channel_configs: Dict[ChannelType, ChannelConfig] = {}
        self.active_sessions: Dict[str, ChannelSession] = {}
        self.message_queue: List[OmnichannelMessage] = []
        
        # Initialize components
        self.smart_watch_integration.register_voice_shortcuts()
        
    def configure_channel(self, channel_type: ChannelType, config: Dict[str, Any]):
        """Configure a channel integration"""
        
        channel_config = ChannelConfig(
            channel_type=channel_type,
            api_key=config.get("api_key"),
            webhook_url=config.get("webhook_url"),
            auth_token=config.get("auth_token"),
            settings=config.get("settings", {}),
            rate_limits=config.get("rate_limits", {}),
            enabled=config.get("enabled", True)
        )
        
        self.channel_configs[channel_type] = channel_config
        
        # Initialize specific integrations
        if channel_type == ChannelType.WHATSAPP:
            self.whatsapp_integration = WhatsAppBusinessIntegration(
                access_token=config["api_key"],
                phone_number_id=config["phone_number_id"],
                webhook_verify_token=config["webhook_verify_token"]
            )
        elif channel_type in [ChannelType.FACEBOOK_MESSENGER, ChannelType.INSTAGRAM_DM, ChannelType.TWITTER_DM]:
            self.social_media_integration.register_platform(channel_type, config)
        
        logger.info(f"Configured channel: {channel_type.value}")
    
    async def create_mobile_ordering_link(self, 
                                        restaurant_id: str,
                                        table_number: Optional[str] = None,
                                        include_qr: bool = True) -> Dict[str, Any]:
        """Create mobile ordering link with QR code"""
        
        # Create deep link
        deep_link = self.deep_link_manager.create_order_deep_link(
            restaurant_id=restaurant_id,
            table_number=table_number
        )
        
        # Create universal link
        universal_url = self.deep_link_manager.create_universal_link(deep_link)
        
        result = {
            "link_id": deep_link.link_id,
            "deep_link_url": f"{deep_link.scheme}://{deep_link.host}{deep_link.path}",
            "universal_url": universal_url,
            "expires_at": deep_link.expiry.isoformat() if deep_link.expiry else None
        }
        
        # Add QR code if requested
        if include_qr:
            qr_bytes = self.deep_link_manager.generate_qr_with_deep_link(deep_link)
            result["qr_code"] = base64.b64encode(qr_bytes).decode('utf-8')
        
        # Add app configs
        result["app_clip_config"] = self.deep_link_manager.create_app_clip_config(deep_link)
        result["instant_app_config"] = self.deep_link_manager.create_android_instant_app_config(deep_link)
        
        return result
    
    async def process_cross_channel_message(self, message: OmnichannelMessage) -> Dict[str, Any]:
        """Process message from any channel"""
        
        # Add to message queue
        self.message_queue.append(message)
        
        # Route to appropriate handler
        if message.channel_type == ChannelType.WHATSAPP and self.whatsapp_integration:
            return await self._handle_whatsapp_message(message)
        elif message.channel_type == ChannelType.SMART_WATCH:
            return await self._handle_smartwatch_message(message)
        elif message.channel_type in [ChannelType.FACEBOOK_MESSENGER, ChannelType.INSTAGRAM_DM, ChannelType.TWITTER_DM]:
            return await self._handle_social_media_message(message)
        else:
            return {"error": "Unsupported channel type"}
    
    async def _handle_whatsapp_message(self, message: OmnichannelMessage) -> Dict[str, Any]:
        """Handle WhatsApp message"""
        if not self.whatsapp_integration:
            return {"error": "WhatsApp not configured"}
        
        # Process based on message type
        if message.message_type == MessageType.ORDER_INITIATION:
            await self.whatsapp_integration.send_voice_ordering_menu(
                message.sender_id, 
                message.content.get("restaurant_id", "default")
            )
        
        return {"status": "processed", "channel": "whatsapp"}
    
    async def _handle_smartwatch_message(self, message: OmnichannelMessage) -> Dict[str, Any]:
        """Handle smartwatch message"""
        
        result = await self.smart_watch_integration.process_watch_order(
            watch_id=message.sender_id,
            user_id=message.content.get("user_id", "unknown"),
            voice_command=message.content.get("voice_command", ""),
            location=message.content.get("location")
        )
        
        return {"status": "processed", "channel": "smartwatch", "result": result}
    
    async def _handle_social_media_message(self, message: OmnichannelMessage) -> Dict[str, Any]:
        """Handle social media message"""
        
        # Process promotional or customer service messages
        if message.message_type == MessageType.PROMOTIONAL:
            success = await self.social_media_integration.send_promotional_message(
                message.channel_type,
                message.sender_id,
                message.content
            )
            return {"status": "processed" if success else "failed", "channel": message.channel_type.value}
        
        return {"status": "processed", "channel": message.channel_type.value}
    
    async def broadcast_order_update(self, 
                                   customer_id: str,
                                   order_id: str,
                                   status: str,
                                   channels: List[ChannelType] = None) -> Dict[str, Any]:
        """Broadcast order update across all customer's channels"""
        
        if channels is None:
            # Find all channels for customer
            channels = self._get_customer_channels(customer_id)
        
        results = {}
        
        for channel in channels:
            try:
                if channel == ChannelType.WHATSAPP and self.whatsapp_integration:
                    success = await self.whatsapp_integration.send_order_status_template(
                        customer_id, order_id, status
                    )
                    results[channel.value] = "success" if success else "failed"
                elif channel in [ChannelType.FACEBOOK_MESSENGER, ChannelType.INSTAGRAM_DM]:
                    # Send via social media
                    content = {
                        "text": f"Order {order_id} is now {status}",
                        "order_id": order_id,
                        "status": status
                    }
                    success = await self.social_media_integration.send_promotional_message(
                        channel, customer_id, content
                    )
                    results[channel.value] = "success" if success else "failed"
                else:
                    results[channel.value] = "not_configured"
            except Exception as e:
                logger.error(f"Error broadcasting to {channel.value}: {e}")
                results[channel.value] = f"error: {str(e)}"
        
        return results
    
    def _get_customer_channels(self, customer_id: str) -> List[ChannelType]:
        """Get all channels for a customer"""
        
        # Find customer sessions across all channels
        channels = []
        
        for session in self.active_sessions.values():
            if session.customer_id == customer_id:
                channels.append(session.channel_type)
        
        return list(set(channels))  # Remove duplicates
    
    async def health_check_all_channels(self) -> Dict[str, Any]:
        """Perform health check on all configured channels"""
        
        health_status = {}
        
        for channel_type, config in self.channel_configs.items():
            try:
                if channel_type == ChannelType.WHATSAPP and self.whatsapp_integration:
                    # Test WhatsApp API
                    status = "healthy"  # Would make actual API call
                elif channel_type == ChannelType.SMART_WATCH:
                    # Test smartwatch connectivity
                    status = "healthy"
                else:
                    status = "not_implemented"
                
                health_status[channel_type.value] = {
                    "status": status,
                    "last_check": datetime.now().isoformat(),
                    "enabled": config.enabled
                }
                
            except Exception as e:
                health_status[channel_type.value] = {
                    "status": "error",
                    "error": str(e),
                    "last_check": datetime.now().isoformat(),
                    "enabled": config.enabled
                }
        
        return health_status
    
    def get_integration_analytics(self) -> Dict[str, Any]:
        """Get analytics for all channel integrations"""
        
        return {
            "total_channels": len(self.channel_configs),
            "active_sessions": len(self.active_sessions),
            "messages_processed": len(self.message_queue),
            "channel_breakdown": {
                channel_type.value: {
                    "configured": channel_type in self.channel_configs,
                    "enabled": self.channel_configs.get(channel_type, ChannelConfig(channel_type)).enabled,
                    "active_sessions": len([s for s in self.active_sessions.values() if s.channel_type == channel_type])
                }
                for channel_type in ChannelType
            },
            "deep_links_created": len(self.deep_link_manager.deep_links),
            "watch_shortcuts": len(self.smart_watch_integration.voice_shortcuts)
        }

# ================================
# GLOBAL INSTANCE
# ================================

omnichannel_hub = OmnichannelHub()

# ================================
# DEMO FUNCTIONS
# ================================

async def demo_omnichannel_integration():
    """Demonstrate omnichannel integration capabilities"""
    print("🌐 Omnichannel Integration Hub Demo")
    print("=" * 50)
    
    # Configure channels
    print("1. Configuring Channels...")
    
    # WhatsApp configuration
    whatsapp_config = {
        "api_key": "demo_access_token",
        "phone_number_id": "123456789",
        "webhook_verify_token": "demo_verify_token",
        "enabled": True
    }
    omnichannel_hub.configure_channel(ChannelType.WHATSAPP, whatsapp_config)
    
    # Social media configuration
    facebook_config = {
        "api_key": "demo_facebook_token",
        "webhook_url": "https://api.ghostvoice.com/webhook/facebook",
        "enabled": True
    }
    omnichannel_hub.configure_channel(ChannelType.FACEBOOK_MESSENGER, facebook_config)
    
    print("   ✅ WhatsApp Business configured")
    print("   ✅ Facebook Messenger configured")
    
    # Create mobile ordering link
    print("\n2. Creating Mobile Ordering Link...")
    
    mobile_link = await omnichannel_hub.create_mobile_ordering_link(
        restaurant_id="demo_restaurant_123",
        table_number="A4",
        include_qr=True
    )
    
    print(f"   Link ID: {mobile_link['link_id']}")
    print(f"   Universal URL: {mobile_link['universal_url']}")
    print(f"   QR Code: {'Generated' if mobile_link.get('qr_code') else 'Not generated'}")
    print(f"   Expires: {mobile_link.get('expires_at', 'Never')}")
    
    # Demo smartwatch integration
    print("\n3. Smartwatch Integration Demo...")
    
    watch_config = omnichannel_hub.smart_watch_integration.create_watch_app_config()
    print(f"   App Name: {watch_config['app_name']}")
    print(f"   Complications: {len(watch_config['complications'])}")
    print(f"   Voice Shortcuts: {len(watch_config['voice_shortcuts'])}")
    
    # Simulate smartwatch order
    watch_message = OmnichannelMessage(
        message_id="watch_msg_001",
        channel_type=ChannelType.SMART_WATCH,
        message_type=MessageType.ORDER_INITIATION,
        sender_id="watch_device_123",
        content={
            "user_id": "customer_456",
            "voice_command": "Order my usual coffee",
            "location": {"lat": 40.7128, "lng": -74.0060}
        }
    )
    
    watch_result = await omnichannel_hub.process_cross_channel_message(watch_message)
    print(f"   Watch Order Result: {watch_result.get('result', {}).get('status', 'unknown')}")
    
    # Demo cross-channel messaging
    print("\n4. Cross-Channel Messaging Demo...")
    
    # Simulate WhatsApp message
    whatsapp_message = OmnichannelMessage(
        message_id="wa_msg_001",
        channel_type=ChannelType.WHATSAPP,
        message_type=MessageType.ORDER_INITIATION,
        sender_id="+1234567890",
        content={
            "restaurant_id": "demo_restaurant_123",
            "message": "I want to order food"
        }
    )
    
    wa_result = await omnichannel_hub.process_cross_channel_message(whatsapp_message)
    print(f"   WhatsApp Message Result: {wa_result.get('status', 'unknown')}")
    
    # Health check
    print("\n5. Channel Health Check...")
    
    health_status = await omnichannel_hub.health_check_all_channels()
    for channel, status in health_status.items():
        status_emoji = "✅" if status["status"] == "healthy" else "❌" if status["status"] == "error" else "⚠️"
        print(f"   {status_emoji} {channel}: {status['status']}")
    
    # Analytics
    print("\n6. Integration Analytics:")
    
    analytics = omnichannel_hub.get_integration_analytics()
    print(f"   Total Channels: {analytics['total_channels']}")
    print(f"   Active Sessions: {analytics['active_sessions']}")
    print(f"   Messages Processed: {analytics['messages_processed']}")
    print(f"   Deep Links Created: {analytics['deep_links_created']}")
    
    print("\n✅ Omnichannel Integration Demonstrated!")
    print("   - Mobile app deep linking with QR codes")
    print("   - WhatsApp Business voice ordering")
    print("   - Social media integration")
    print("   - Smartwatch voice shortcuts")
    print("   - Cross-channel messaging")
    print("   - Real-time health monitoring")

if __name__ == "__main__":
    asyncio.run(demo_omnichannel_integration())