"""
AI Chat Agent Integration for Mobile Apps
Embeddable voice-enabled chat widget for existing restaurant mobile apps
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import re
import base64
from io import BytesIO

logger = logging.getLogger(__name__)

# ================================
# CHAT AGENT DATA MODELS
# ================================

class MessageType(Enum):
    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"
    QUICK_REPLY = "quick_reply"
    CARD = "card"
    CAROUSEL = "carousel"
    TYPING_INDICATOR = "typing_indicator"
    ORDER_SUMMARY = "order_summary"
    PAYMENT_REQUEST = "payment_request"

class ConversationState(Enum):
    GREETING = "greeting"
    MENU_BROWSING = "menu_browsing"
    ITEM_SELECTION = "item_selection"
    CUSTOMIZATION = "customization"
    ORDER_BUILDING = "order_building"
    ORDER_REVIEW = "order_review"
    PAYMENT = "payment"
    CONFIRMATION = "confirmation"
    COMPLETED = "completed"
    ERROR = "error"

class IntentType(Enum):
    ORDER_FOOD = "order_food"
    VIEW_MENU = "view_menu"
    ADD_ITEM = "add_item"
    REMOVE_ITEM = "remove_item"
    MODIFY_ITEM = "modify_item"
    CHECK_PRICE = "check_price"
    ASK_RECOMMENDATION = "ask_recommendation"
    DIETARY_RESTRICTIONS = "dietary_restrictions"
    ORDER_STATUS = "order_status"
    CANCEL_ORDER = "cancel_order"
    CONTACT_SUPPORT = "contact_support"
    START_OVER = "start_over"

@dataclass
class ChatMessage:
    """Individual chat message"""
    message_id: str
    session_id: str
    sender: str  # "user" or "agent"
    message_type: MessageType
    content: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    intent: Optional[IntentType] = None
    confidence: float = 0.0
    entities: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ChatSession:
    """Chat session with conversation state"""
    session_id: str
    customer_id: str
    restaurant_id: str
    app_id: str  # Mobile app identifier
    started_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    state: ConversationState = ConversationState.GREETING
    context: Dict[str, Any] = field(default_factory=dict)
    current_order: Dict[str, Any] = field(default_factory=dict)
    messages: List[ChatMessage] = field(default_factory=list)
    preferences: Dict[str, Any] = field(default_factory=dict)
    is_active: bool = True

@dataclass
class MenuItem:
    """Menu item for chat ordering"""
    item_id: str
    name: str
    description: str
    price: float
    category: str
    image_url: Optional[str] = None
    customizations: List[Dict[str, Any]] = field(default_factory=list)
    dietary_tags: List[str] = field(default_factory=list)
    popularity_score: float = 0.0
    available: bool = True

@dataclass
class OrderItem:
    """Item in current order"""
    item_id: str
    name: str
    quantity: int
    base_price: float
    customizations: Dict[str, Any] = field(default_factory=dict)
    special_requests: str = ""
    total_price: float = 0.0

# ================================
# NATURAL LANGUAGE PROCESSING
# ================================

class VoiceToOrderNLP:
    """Natural language processing for voice orders"""
    
    def __init__(self):
        self.menu_keywords = {}
        self.quantity_patterns = [
            r'(\d+)\s*(of|pieces?|orders?)?',
            r'(one|two|three|four|five|six|seven|eight|nine|ten)',
            r'(a|an)\s+',
            r'(double|triple|quad)'
        ]
        self.modification_keywords = {
            'size': ['small', 'medium', 'large', 'extra large', 'mini', 'regular'],
            'temperature': ['hot', 'cold', 'iced', 'warm', 'frozen'],
            'preparation': ['grilled', 'fried', 'baked', 'steamed', 'raw'],
            'dietary': ['no cheese', 'no onions', 'extra sauce', 'on the side', 'light', 'extra'],
            'urgency': ['rush', 'asap', 'quick', 'fast', 'when ready']
        }
        
    def initialize_menu_keywords(self, menu_items: List[MenuItem]):
        """Initialize keyword matching for menu items"""
        for item in menu_items:
            keywords = self._extract_keywords(item.name, item.description)
            self.menu_keywords[item.item_id] = {
                'item': item,
                'keywords': keywords,
                'aliases': self._generate_aliases(item.name)
            }
    
    def _extract_keywords(self, name: str, description: str) -> List[str]:
        """Extract searchable keywords from item name and description"""
        text = f"{name} {description}".lower()
        
        # Remove common words and extract meaningful terms
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'with', 'on', 'in', 'of', 'for', 'to'}
        words = re.findall(r'\b\w+\b', text)
        keywords = [w for w in words if w not in stop_words and len(w) > 2]
        
        return list(set(keywords))
    
    def _generate_aliases(self, name: str) -> List[str]:
        """Generate common aliases for menu items"""
        aliases = []
        
        # Common food aliases
        alias_map = {
            'burger': ['hamburger', 'cheeseburger', 'sandwich'],
            'fries': ['french fries', 'chips', 'potato'],
            'soda': ['drink', 'soft drink', 'cola', 'coke', 'pepsi'],
            'pizza': ['pie'],
            'chicken': ['chick'],
            'coffee': ['latte', 'cappuccino', 'espresso'],
        }
        
        name_lower = name.lower()
        for key, values in alias_map.items():
            if key in name_lower:
                aliases.extend(values)
        
        return aliases
    
    async def parse_voice_order(self, voice_text: str, session: ChatSession) -> Dict[str, Any]:
        """Parse voice input into structured order information"""
        
        voice_text = voice_text.lower().strip()
        
        # Extract intent
        intent = self._classify_intent(voice_text)
        
        # Extract entities
        entities = {
            'items': self._extract_menu_items(voice_text),
            'quantities': self._extract_quantities(voice_text),
            'modifications': self._extract_modifications(voice_text),
            'special_requests': self._extract_special_requests(voice_text)
        }
        
        # Calculate confidence
        confidence = self._calculate_confidence(intent, entities)
        
        return {
            'intent': intent,
            'entities': entities,
            'confidence': confidence,
            'raw_text': voice_text,
            'parsed_items': self._build_order_items(entities),
            'suggestions': self._generate_suggestions(voice_text, entities)
        }
    
    def _classify_intent(self, text: str) -> IntentType:
        """Classify user intent from text"""
        
        intent_patterns = {
            IntentType.ORDER_FOOD: [
                'i want', 'i\'d like', 'can i get', 'order', 'buy', 'purchase',
                'give me', 'i\'ll have', 'i\'ll take'
            ],
            IntentType.VIEW_MENU: [
                'menu', 'what do you have', 'what\'s available', 'show me',
                'what can i order', 'options'
            ],
            IntentType.ADD_ITEM: [
                'add', 'also', 'and', 'plus', 'include', 'with that'
            ],
            IntentType.REMOVE_ITEM: [
                'remove', 'delete', 'take off', 'without', 'cancel', 'no more'
            ],
            IntentType.MODIFY_ITEM: [
                'change', 'modify', 'make it', 'instead', 'switch', 'replace'
            ],
            IntentType.CHECK_PRICE: [
                'cost', 'price', 'how much', 'total', 'expensive'
            ],
            IntentType.ASK_RECOMMENDATION: [
                'recommend', 'suggest', 'popular', 'best', 'favorite', 'what\'s good'
            ],
            IntentType.START_OVER: [
                'start over', 'restart', 'begin again', 'new order', 'clear'
            ]
        }
        
        for intent, patterns in intent_patterns.items():
            if any(pattern in text for pattern in patterns):
                return intent
        
        return IntentType.ORDER_FOOD  # Default intent
    
    def _extract_menu_items(self, text: str) -> List[Dict[str, Any]]:
        """Extract menu items mentioned in text"""
        found_items = []
        
        for item_id, item_data in self.menu_keywords.items():
            item = item_data['item']
            keywords = item_data['keywords']
            aliases = item_data['aliases']
            
            # Check for exact name match
            if item.name.lower() in text:
                found_items.append({
                    'item_id': item_id,
                    'item': item,
                    'confidence': 0.95,
                    'match_type': 'exact_name'
                })
                continue
            
            # Check for keyword matches
            keyword_matches = sum(1 for keyword in keywords if keyword in text)
            if keyword_matches > 0:
                confidence = min(0.8, keyword_matches / len(keywords))
                found_items.append({
                    'item_id': item_id,
                    'item': item,
                    'confidence': confidence,
                    'match_type': 'keywords'
                })
                continue
            
            # Check for alias matches
            alias_matches = sum(1 for alias in aliases if alias in text)
            if alias_matches > 0:
                found_items.append({
                    'item_id': item_id,
                    'item': item,
                    'confidence': 0.7,
                    'match_type': 'alias'
                })
        
        # Sort by confidence and return top matches
        found_items.sort(key=lambda x: x['confidence'], reverse=True)
        return found_items[:5]  # Return top 5 matches
    
    def _extract_quantities(self, text: str) -> Dict[str, int]:
        """Extract quantities from text"""
        quantities = {}
        
        # Number patterns
        number_words = {
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
            'a': 1, 'an': 1, 'single': 1, 'double': 2, 'triple': 3
        }
        
        # Extract numeric quantities
        digit_matches = re.findall(r'(\d+)', text)
        for match in digit_matches:
            quantities[f'numeric_{match}'] = int(match)
        
        # Extract word quantities
        for word, number in number_words.items():
            if word in text:
                quantities[f'word_{word}'] = number
        
        return quantities
    
    def _extract_modifications(self, text: str) -> Dict[str, List[str]]:
        """Extract item modifications from text"""
        modifications = {}
        
        for mod_type, keywords in self.modification_keywords.items():
            found_mods = [kw for kw in keywords if kw in text]
            if found_mods:
                modifications[mod_type] = found_mods
        
        return modifications
    
    def _extract_special_requests(self, text: str) -> List[str]:
        """Extract special requests and custom modifications"""
        special_patterns = [
            r'no (\w+)',
            r'extra (\w+)',
            r'light (\w+)',
            r'on the side',
            r'well done',
            r'rare',
            r'medium rare',
            r'make it (\w+)'
        ]
        
        requests = []
        for pattern in special_patterns:
            matches = re.findall(pattern, text)
            requests.extend(matches)
        
        return requests
    
    def _calculate_confidence(self, intent: IntentType, entities: Dict[str, Any]) -> float:
        """Calculate overall confidence in the parse"""
        
        # Base confidence from entity extraction
        item_confidence = 0.0
        if entities['items']:
            item_confidence = max(item['confidence'] for item in entities['items'])
        
        quantity_confidence = 0.8 if entities['quantities'] else 0.5
        modification_confidence = 0.9 if entities['modifications'] else 0.7
        
        # Weighted average
        weights = [0.5, 0.2, 0.3]  # items, quantities, modifications
        confidences = [item_confidence, quantity_confidence, modification_confidence]
        
        overall_confidence = sum(w * c for w, c in zip(weights, confidences))
        return min(0.95, overall_confidence)
    
    def _build_order_items(self, entities: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Build structured order items from extracted entities"""
        order_items = []
        
        items = entities.get('items', [])
        quantities = entities.get('quantities', {})
        modifications = entities.get('modifications', {})
        
        for item_data in items:
            item = item_data['item']
            
            # Determine quantity
            quantity = 1
            if quantities:
                quantity = max(quantities.values())
            
            # Build order item
            order_item = {
                'item_id': item.item_id,
                'name': item.name,
                'quantity': quantity,
                'base_price': item.price,
                'modifications': modifications,
                'confidence': item_data['confidence']
            }
            
            order_items.append(order_item)
        
        return order_items
    
    def _generate_suggestions(self, text: str, entities: Dict[str, Any]) -> List[str]:
        """Generate helpful suggestions based on partial matches"""
        suggestions = []
        
        # If no items found, suggest popular items
        if not entities.get('items'):
            suggestions.append("I didn't catch that. Could you try saying something like 'I want a burger' or 'Get me a pizza'?")
            suggestions.append("You can also say 'Show me the menu' to see all available items.")
        
        # If multiple items found with low confidence
        elif len(entities['items']) > 1:
            item_names = [item['item']['name'] for item in entities['items'][:3]]
            suggestions.append(f"Did you mean: {', '.join(item_names)}?")
        
        return suggestions

# ================================
# CHAT AGENT CORE
# ================================

class AIChatAgent:
    """Main AI chat agent for voice ordering"""
    
    def __init__(self):
        self.nlp_processor = VoiceToOrderNLP()
        self.active_sessions: Dict[str, ChatSession] = {}
        self.menu_items: List[MenuItem] = []
        self.conversation_flows = self._initialize_conversation_flows()
        
    def load_menu(self, menu_items: List[MenuItem]):
        """Load restaurant menu for the chat agent"""
        self.menu_items = menu_items
        self.nlp_processor.initialize_menu_keywords(menu_items)
        logger.info(f"Loaded {len(menu_items)} menu items")
    
    def _initialize_conversation_flows(self) -> Dict[ConversationState, Dict[str, Any]]:
        """Initialize conversation flow patterns"""
        return {
            ConversationState.GREETING: {
                'welcome_messages': [
                    "Hi! I'm here to help you order. You can speak your order or type it - whatever's easier! 🎙️",
                    "Welcome! Ready to order? Just tell me what you'd like! 😊",
                    "Hey there! I can take your order by voice or text. What sounds good today? 🍕"
                ],
                'quick_replies': [
                    "🎤 Voice Order",
                    "📋 View Menu", 
                    "🔥 Popular Items",
                    "💬 Text Order"
                ],
                'next_states': [ConversationState.MENU_BROWSING, ConversationState.ITEM_SELECTION]
            },
            ConversationState.MENU_BROWSING: {
                'prompts': [
                    "Here's our menu! You can say the name of any item you'd like.",
                    "What catches your eye? Just tell me what you want to order.",
                    "Browse through our menu and let me know what sounds good!"
                ],
                'next_states': [ConversationState.ITEM_SELECTION]
            },
            ConversationState.ITEM_SELECTION: {
                'prompts': [
                    "Great choice! Would you like to customize that or add it as-is?",
                    "Perfect! Any special requests for that item?",
                    "Excellent! Should I add that to your order?"
                ],
                'next_states': [ConversationState.CUSTOMIZATION, ConversationState.ORDER_BUILDING]
            },
            ConversationState.ORDER_BUILDING: {
                'prompts': [
                    "Added! Anything else you'd like to order?",
                    "Got it! What else can I get for you?",
                    "Perfect! Ready to checkout or want to add more?"
                ],
                'next_states': [ConversationState.ITEM_SELECTION, ConversationState.ORDER_REVIEW]
            },
            ConversationState.ORDER_REVIEW: {
                'prompts': [
                    "Here's your order summary. Everything look correct?",
                    "Let me review your order with you. All set?",
                    "Your order is ready for checkout. Confirm to proceed!"
                ],
                'next_states': [ConversationState.PAYMENT, ConversationState.ITEM_SELECTION]
            }
        }
    
    async def start_session(self, customer_id: str, restaurant_id: str, app_id: str, 
                          customer_preferences: Dict[str, Any] = None) -> ChatSession:
        """Start new chat session"""
        
        session_id = f"chat_{customer_id}_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        session = ChatSession(
            session_id=session_id,
            customer_id=customer_id,
            restaurant_id=restaurant_id,
            app_id=app_id,
            preferences=customer_preferences or {}
        )
        
        self.active_sessions[session_id] = session
        
        # Send welcome message
        welcome_message = await self._create_welcome_message(session)
        session.messages.append(welcome_message)
        
        logger.info(f"Started chat session {session_id} for customer {customer_id}")
        return session
    
    async def process_message(self, session_id: str, message_content: str, 
                            message_type: MessageType = MessageType.TEXT) -> Dict[str, Any]:
        """Process incoming message and generate response"""
        
        if session_id not in self.active_sessions:
            return {"error": "Session not found"}
        
        session = self.active_sessions[session_id]
        session.last_activity = datetime.now()
        
        # Create incoming message
        incoming_message = ChatMessage(
            message_id=f"msg_{int(time.time())}_{uuid.uuid4().hex[:8]}",
            session_id=session_id,
            sender="user",
            message_type=message_type,
            content={"text": message_content}
        )
        
        # Process message based on type
        if message_type == MessageType.VOICE:
            parse_result = await self.nlp_processor.parse_voice_order(message_content, session)
            incoming_message.intent = parse_result['intent']
            incoming_message.confidence = parse_result['confidence']
            incoming_message.entities = parse_result['entities']
        else:
            # Simple text processing
            parse_result = await self.nlp_processor.parse_voice_order(message_content, session)
            incoming_message.intent = parse_result['intent']
            incoming_message.entities = parse_result['entities']
        
        session.messages.append(incoming_message)
        
        # Generate response
        response = await self._generate_response(session, incoming_message, parse_result)
        
        # Create response message
        response_message = ChatMessage(
            message_id=f"msg_{int(time.time())}_{uuid.uuid4().hex[:8]}",
            session_id=session_id,
            sender="agent",
            message_type=response['message_type'],
            content=response['content']
        )
        
        session.messages.append(response_message)
        
        return {
            "session_id": session_id,
            "response": response,
            "session_state": session.state.value,
            "order_summary": self._get_order_summary(session),
            "suggestions": parse_result.get('suggestions', [])
        }
    
    async def _create_welcome_message(self, session: ChatSession) -> ChatMessage:
        """Create personalized welcome message"""
        
        flows = self.conversation_flows[ConversationState.GREETING]
        welcome_text = flows['welcome_messages'][0]  # Could randomize
        
        # Personalize if we have customer preferences
        if session.preferences.get('name'):
            welcome_text = f"Hi {session.preferences['name']}! " + welcome_text
        
        content = {
            "text": welcome_text,
            "quick_replies": flows['quick_replies'],
            "show_voice_button": True,
            "show_menu_button": True
        }
        
        return ChatMessage(
            message_id=f"msg_{int(time.time())}_{uuid.uuid4().hex[:8]}",
            session_id=session.session_id,
            sender="agent",
            message_type=MessageType.TEXT,
            content=content
        )
    
    async def _generate_response(self, session: ChatSession, message: ChatMessage, 
                               parse_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate appropriate response based on message and context"""
        
        intent = message.intent
        entities = message.entities
        
        # Handle different intents
        if intent == IntentType.ORDER_FOOD:
            return await self._handle_order_intent(session, entities, parse_result)
        elif intent == IntentType.VIEW_MENU:
            return await self._handle_menu_intent(session)
        elif intent == IntentType.ADD_ITEM:
            return await self._handle_add_item_intent(session, entities)
        elif intent == IntentType.REMOVE_ITEM:
            return await self._handle_remove_item_intent(session, entities)
        elif intent == IntentType.ASK_RECOMMENDATION:
            return await self._handle_recommendation_intent(session)
        elif intent == IntentType.CHECK_PRICE:
            return await self._handle_price_intent(session)
        elif intent == IntentType.START_OVER:
            return await self._handle_start_over_intent(session)
        else:
            return await self._handle_default_intent(session, message.content.get('text', ''))
    
    async def _handle_order_intent(self, session: ChatSession, entities: Dict[str, Any], 
                                 parse_result: Dict[str, Any]) -> Dict[str, Any]:
        """Handle food ordering intent"""
        
        parsed_items = parse_result.get('parsed_items', [])
        confidence = parse_result.get('confidence', 0.0)
        
        if not parsed_items:
            # No items detected
            return {
                "message_type": MessageType.TEXT,
                "content": {
                    "text": "I didn't catch what you'd like to order. Could you try saying something like 'I want a burger' or tap the menu button to browse? 🍕",
                    "quick_replies": ["📋 View Menu", "🔥 Popular Items", "🎤 Try Voice Again"],
                    "show_voice_button": True
                }
            }
        
        if confidence < 0.7:
            # Low confidence, ask for confirmation
            item_names = [item['name'] for item in parsed_items]
            return {
                "message_type": MessageType.QUICK_REPLY,
                "content": {
                    "text": f"Did you want to order: {', '.join(item_names)}?",
                    "quick_replies": ["✅ Yes, that's right", "❌ No, let me try again", "📋 Show menu instead"],
                    "pending_items": parsed_items
                }
            }
        
        # High confidence, add items to order
        for item_data in parsed_items:
            await self._add_item_to_order(session, item_data)
        
        session.state = ConversationState.ORDER_BUILDING
        
        order_summary = self._get_order_summary(session)
        item_names = [item['name'] for item in parsed_items]
        
        return {
            "message_type": MessageType.ORDER_SUMMARY,
            "content": {
                "text": f"Added {', '.join(item_names)} to your order! 🎉",
                "order_summary": order_summary,
                "quick_replies": ["➕ Add more", "🛒 Checkout", "🗑️ Remove item"],
                "show_voice_button": True
            }
        }
    
    async def _handle_menu_intent(self, session: ChatSession) -> Dict[str, Any]:
        """Handle menu viewing intent"""
        
        session.state = ConversationState.MENU_BROWSING
        
        # Create menu cards
        menu_cards = []
        categories = {}
        
        # Group items by category
        for item in self.menu_items[:12]:  # Limit to prevent overwhelming
            if item.category not in categories:
                categories[item.category] = []
            categories[item.category].append(item)
        
        # Create cards for each category
        for category, items in categories.items():
            card = {
                "title": category,
                "items": [
                    {
                        "name": item.name,
                        "description": item.description[:50] + "..." if len(item.description) > 50 else item.description,
                        "price": f"${item.price:.2f}",
                        "image_url": item.image_url,
                        "item_id": item.item_id
                    }
                    for item in items[:4]  # Max 4 items per category
                ]
            }
            menu_cards.append(card)
        
        return {
            "message_type": MessageType.CAROUSEL,
            "content": {
                "text": "Here's our menu! Tap any item or just tell me what you'd like! 🎙️",
                "cards": menu_cards,
                "quick_replies": ["🎤 Voice Order", "🔥 Popular Items", "🥗 Dietary Options"],
                "show_voice_button": True
            }
        }
    
    async def _handle_recommendation_intent(self, session: ChatSession) -> Dict[str, Any]:
        """Handle recommendation requests"""
        
        # Get popular items (sorted by popularity_score)
        popular_items = sorted(
            [item for item in self.menu_items if item.popularity_score > 0.7],
            key=lambda x: x.popularity_score,
            reverse=True
        )[:3]
        
        if not popular_items:
            popular_items = self.menu_items[:3]  # Fallback to first 3 items
        
        recommendations = []
        for item in popular_items:
            recommendations.append({
                "name": item.name,
                "description": item.description,
                "price": f"${item.price:.2f}",
                "reason": "Customer favorite!" if item.popularity_score > 0.8 else "Popular choice",
                "item_id": item.item_id
            })
        
        return {
            "message_type": MessageType.CARD,
            "content": {
                "text": "Here are our most popular items! Just say which one you'd like! 🌟",
                "recommendations": recommendations,
                "quick_replies": [f"🍕 {item['name']}" for item in recommendations],
                "show_voice_button": True
            }
        }
    
    async def _add_item_to_order(self, session: ChatSession, item_data: Dict[str, Any]):
        """Add item to current order"""
        
        if 'items' not in session.current_order:
            session.current_order['items'] = []
        
        order_item = OrderItem(
            item_id=item_data['item_id'],
            name=item_data['name'],
            quantity=item_data['quantity'],
            base_price=item_data['base_price'],
            customizations=item_data.get('modifications', {}),
            total_price=item_data['base_price'] * item_data['quantity']
        )
        
        session.current_order['items'].append(order_item)
        
        # Update order total
        session.current_order['total'] = sum(
            item.total_price for item in session.current_order['items']
        )
    
    def _get_order_summary(self, session: ChatSession) -> Dict[str, Any]:
        """Get current order summary"""
        
        if 'items' not in session.current_order:
            return {"items": [], "total": 0.0, "item_count": 0}
        
        items = session.current_order['items']
        
        return {
            "items": [
                {
                    "name": item.name,
                    "quantity": item.quantity,
                    "price": item.total_price,
                    "customizations": item.customizations
                }
                for item in items
            ],
            "total": session.current_order.get('total', 0.0),
            "item_count": len(items),
            "tax": session.current_order.get('total', 0.0) * 0.08,  # 8% tax
            "final_total": session.current_order.get('total', 0.0) * 1.08
        }
    
    async def _handle_add_item_intent(self, session: ChatSession, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Handle adding more items"""
        return await self._handle_order_intent(session, entities, {"parsed_items": [], "confidence": 0.8})
    
    async def _handle_remove_item_intent(self, session: ChatSession, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Handle removing items"""
        # Implementation for item removal
        return {
            "message_type": MessageType.TEXT,
            "content": {
                "text": "Which item would you like to remove?",
                "quick_replies": [item.name for item in session.current_order.get('items', [])]
            }
        }
    
    async def _handle_price_intent(self, session: ChatSession) -> Dict[str, Any]:
        """Handle price inquiries"""
        order_summary = self._get_order_summary(session)
        
        if order_summary['item_count'] == 0:
            return {
                "message_type": MessageType.TEXT,
                "content": {
                    "text": "Your order is empty. What would you like to add? 🛒",
                    "quick_replies": ["📋 View Menu", "🔥 Popular Items"]
                }
            }
        
        return {
            "message_type": MessageType.ORDER_SUMMARY,
            "content": {
                "text": f"Your current total is ${order_summary['final_total']:.2f} (including tax)",
                "order_summary": order_summary,
                "quick_replies": ["🛒 Checkout", "➕ Add more", "🗑️ Remove item"]
            }
        }
    
    async def _handle_start_over_intent(self, session: ChatSession) -> Dict[str, Any]:
        """Handle starting over"""
        session.current_order = {}
        session.state = ConversationState.GREETING
        
        return {
            "message_type": MessageType.TEXT,
            "content": {
                "text": "No problem! Let's start fresh. What would you like to order? 🎙️",
                "quick_replies": ["🎤 Voice Order", "📋 View Menu", "🔥 Popular Items"],
                "show_voice_button": True
            }
        }
    
    async def _handle_default_intent(self, session: ChatSession, text: str) -> Dict[str, Any]:
        """Handle unrecognized intents"""
        
        suggestions = [
            "Try saying 'I want a burger' or 'Show me the menu'",
            "You can also tap the voice button and speak your order",
            "Need help? Just ask for recommendations!"
        ]
        
        return {
            "message_type": MessageType.TEXT,
            "content": {
                "text": "I didn't quite understand that. " + suggestions[0],
                "quick_replies": ["🎤 Voice Order", "📋 View Menu", "💡 Help"],
                "show_voice_button": True,
                "suggestions": suggestions
            }
        }
    
    def get_session_analytics(self, session_id: str) -> Dict[str, Any]:
        """Get analytics for a chat session"""
        
        if session_id not in self.active_sessions:
            return {"error": "Session not found"}
        
        session = self.active_sessions[session_id]
        
        # Calculate metrics
        total_messages = len(session.messages)
        user_messages = [msg for msg in session.messages if msg.sender == "user"]
        voice_messages = [msg for msg in user_messages if msg.message_type == MessageType.VOICE]
        
        duration = (session.last_activity - session.started_at).total_seconds()
        
        return {
            "session_id": session_id,
            "duration_seconds": duration,
            "total_messages": total_messages,
            "user_messages": len(user_messages),
            "voice_messages": len(voice_messages),
            "voice_usage_rate": len(voice_messages) / len(user_messages) if user_messages else 0,
            "current_state": session.state.value,
            "order_value": session.current_order.get('total', 0.0),
            "items_in_order": len(session.current_order.get('items', [])),
            "conversion_stage": self._get_conversion_stage(session)
        }
    
    def _get_conversion_stage(self, session: ChatSession) -> str:
        """Determine conversion stage for analytics"""
        
        if session.state == ConversationState.COMPLETED:
            return "completed"
        elif session.state in [ConversationState.PAYMENT, ConversationState.ORDER_REVIEW]:
            return "checkout"
        elif session.current_order.get('items'):
            return "items_added"
        elif session.state in [ConversationState.MENU_BROWSING, ConversationState.ITEM_SELECTION]:
            return "browsing"
        else:
            return "initial"

# ================================
# MOBILE APP INTEGRATION SDK
# ================================

class MobileAppChatSDK:
    """SDK for integrating chat agent into mobile apps"""
    
    def __init__(self, api_key: str, restaurant_id: str):
        self.api_key = api_key
        self.restaurant_id = restaurant_id
        self.chat_agent = AIChatAgent()
        
    def initialize_widget_config(self) -> Dict[str, Any]:
        """Get configuration for mobile app chat widget"""
        
        return {
            "widget_id": f"ghostvoice_chat_{self.restaurant_id}",
            "appearance": {
                "primary_color": "#FF6B35",
                "secondary_color": "#2C3E50",
                "font_family": "system",
                "border_radius": 12,
                "chat_bubble_color": "#F8F9FA",
                "user_bubble_color": "#FF6B35",
                "agent_bubble_color": "#E9ECEF"
            },
            "features": {
                "voice_input": True,
                "voice_button_text": "🎙️ Speak Order",
                "quick_replies": True,
                "menu_integration": True,
                "order_summary": True,
                "typing_indicators": True,
                "read_receipts": False
            },
            "behavior": {
                "auto_open": False,
                "greeting_delay_ms": 1000,
                "session_timeout_minutes": 30,
                "enable_sound": True,
                "haptic_feedback": True
            },
            "integration": {
                "webhook_url": f"https://api.ghostvoice.com/chat/webhook/{self.restaurant_id}",
                "auth_header": f"Bearer {self.api_key}",
                "order_callback": "app://order/checkout",
                "menu_callback": "app://menu/view"
            }
        }
    
    def get_javascript_sdk(self) -> str:
        """Get JavaScript SDK for web-based mobile apps"""
        
        return f"""
// GhostVoice Chat SDK v1.0
class GhostVoiceChatSDK {{
    constructor(config) {{
        this.config = config;
        this.sessionId = null;
        this.isInitialized = false;
        this.websocket = null;
    }}
    
    async initialize() {{
        // Initialize chat widget
        this.createChatWidget();
        this.setupEventListeners();
        this.isInitialized = true;
        console.log('GhostVoice Chat SDK initialized');
    }}
    
    createChatWidget() {{
        const widget = document.createElement('div');
        widget.id = this.config.widget_id;
        widget.innerHTML = `
            <div class="gv-chat-container">
                <div class="gv-chat-header">
                    <span>Order Assistant</span>
                    <button class="gv-close-btn">×</button>
                </div>
                <div class="gv-chat-messages"></div>
                <div class="gv-chat-input">
                    <button class="gv-voice-btn">🎙️</button>
                    <input type="text" placeholder="Type or speak your order...">
                    <button class="gv-send-btn">Send</button>
                </div>
            </div>
        `;
        document.body.appendChild(widget);
    }}
    
    async startSession(customerId, preferences = {{}}) {{
        const response = await fetch('/api/chat/start', {{
            method: 'POST',
            headers: {{
                'Content-Type': 'application/json',
                'Authorization': this.config.integration.auth_header
            }},
            body: JSON.stringify({{
                customer_id: customerId,
                restaurant_id: '{self.restaurant_id}',
                app_id: this.config.widget_id,
                preferences: preferences
            }})
        }});
        
        const data = await response.json();
        this.sessionId = data.session_id;
        return data;
    }}
    
    async sendMessage(message, type = 'text') {{
        if (!this.sessionId) {{
            throw new Error('Session not started');
        }}
        
        const response = await fetch('/api/chat/message', {{
            method: 'POST',
            headers: {{
                'Content-Type': 'application/json',
                'Authorization': this.config.integration.auth_header
            }},
            body: JSON.stringify({{
                session_id: this.sessionId,
                message: message,
                type: type
            }})
        }});
        
        return await response.json();
    }}
    
    startVoiceRecording() {{
        // Voice recording implementation
        if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {{
            navigator.mediaDevices.getUserMedia({{ audio: true }})
                .then(stream => {{
                    this.mediaRecorder = new MediaRecorder(stream);
                    this.audioChunks = [];
                    
                    this.mediaRecorder.ondataavailable = event => {{
                        this.audioChunks.push(event.data);
                    }};
                    
                    this.mediaRecorder.onstop = () => {{
                        const audioBlob = new Blob(this.audioChunks, {{ type: 'audio/wav' }});
                        this.processVoiceInput(audioBlob);
                    }};
                    
                    this.mediaRecorder.start();
                }});
        }}
    }}
    
    stopVoiceRecording() {{
        if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {{
            this.mediaRecorder.stop();
        }}
    }}
    
    async processVoiceInput(audioBlob) {{
        // Convert to text and send
        const formData = new FormData();
        formData.append('audio', audioBlob);
        formData.append('session_id', this.sessionId);
        
        const response = await fetch('/api/chat/voice', {{
            method: 'POST',
            headers: {{
                'Authorization': this.config.integration.auth_header
            }},
            body: formData
        }});
        
        const result = await response.json();
        if (result.text) {{
            return this.sendMessage(result.text, 'voice');
        }}
    }}
}}

// Initialize SDK
const ghostVoiceConfig = {json.dumps(self.initialize_widget_config(), indent=2)};
const chatSDK = new GhostVoiceChatSDK(ghostVoiceConfig);
"""
    
    def get_react_native_component(self) -> str:
        """Get React Native component for native mobile apps"""
        
        return """
import React, { useState, useEffect } from 'react';
import { View, Text, TextInput, TouchableOpacity, FlatList, StyleSheet } from 'react-native';
import Voice from '@react-native-voice/voice';

const GhostVoiceChatWidget = ({ 
    customerId, 
    restaurantId, 
    apiKey, 
    onOrderComplete,
    style 
}) => {
    const [messages, setMessages] = useState([]);
    const [inputText, setInputText] = useState('');
    const [isRecording, setIsRecording] = useState(false);
    const [sessionId, setSessionId] = useState(null);
    
    useEffect(() => {
        initializeChat();
        setupVoiceRecognition();
        
        return () => {
            Voice.destroy().then(Voice.removeAllListeners);
        };
    }, []);
    
    const initializeChat = async () => {
        try {
            const response = await fetch('https://api.ghostvoice.com/chat/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${apiKey}`
                },
                body: JSON.stringify({
                    customer_id: customerId,
                    restaurant_id: restaurantId,
                    app_id: 'react_native_app'
                })
            });
            
            const data = await response.json();
            setSessionId(data.session_id);
            
            // Add welcome message
            if (data.response) {
                addMessage(data.response.content.text, 'agent');
            }
        } catch (error) {
            console.error('Failed to initialize chat:', error);
        }
    };
    
    const setupVoiceRecognition = () => {
        Voice.onSpeechStart = () => setIsRecording(true);
        Voice.onSpeechEnd = () => setIsRecording(false);
        Voice.onSpeechResults = (event) => {
            if (event.value && event.value[0]) {
                sendMessage(event.value[0], 'voice');
            }
        };
    };
    
    const addMessage = (text, sender, type = 'text') => {
        const newMessage = {
            id: Date.now().toString(),
            text,
            sender,
            type,
            timestamp: new Date()
        };
        setMessages(prev => [...prev, newMessage]);
    };
    
    const sendMessage = async (text, type = 'text') => {
        if (!text.trim() || !sessionId) return;
        
        // Add user message
        addMessage(text, 'user', type);
        setInputText('');
        
        try {
            const response = await fetch('https://api.ghostvoice.com/chat/message', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${apiKey}`
                },
                body: JSON.stringify({
                    session_id: sessionId,
                    message: text,
                    type: type
                })
            });
            
            const data = await response.json();
            
            if (data.response) {
                addMessage(data.response.content.text, 'agent');
                
                // Handle order completion
                if (data.session_state === 'payment' && onOrderComplete) {
                    onOrderComplete(data.order_summary);
                }
            }
        } catch (error) {
            console.error('Failed to send message:', error);
            addMessage('Sorry, there was an error. Please try again.', 'agent');
        }
    };
    
    const startVoiceRecording = async () => {
        try {
            await Voice.start('en-US');
        } catch (error) {
            console.error('Voice recording error:', error);
        }
    };
    
    const stopVoiceRecording = async () => {
        try {
            await Voice.stop();
        } catch (error) {
            console.error('Voice stop error:', error);
        }
    };
    
    const renderMessage = ({ item }) => (
        <View style={[
            styles.messageBubble,
            item.sender === 'user' ? styles.userBubble : styles.agentBubble
        ]}>
            <Text style={[
                styles.messageText,
                item.sender === 'user' ? styles.userText : styles.agentText
            ]}>
                {item.text}
            </Text>
            {item.type === 'voice' && (
                <Text style={styles.voiceIndicator}>🎙️</Text>
            )}
        </View>
    );
    
    return (
        <View style={[styles.container, style]}>
            <View style={styles.header}>
                <Text style={styles.headerText}>Order Assistant</Text>
            </View>
            
            <FlatList
                data={messages}
                renderItem={renderMessage}
                keyExtractor={item => item.id}
                style={styles.messagesList}
            />
            
            <View style={styles.inputContainer}>
                <TouchableOpacity
                    style={[styles.voiceButton, isRecording && styles.recording]}
                    onPressIn={startVoiceRecording}
                    onPressOut={stopVoiceRecording}
                >
                    <Text style={styles.voiceButtonText}>
                        {isRecording ? '🔴' : '🎙️'}
                    </Text>
                </TouchableOpacity>
                
                <TextInput
                    style={styles.textInput}
                    value={inputText}
                    onChangeText={setInputText}
                    placeholder="Type or speak your order..."
                    onSubmitEditing={() => sendMessage(inputText)}
                />
                
                <TouchableOpacity
                    style={styles.sendButton}
                    onPress={() => sendMessage(inputText)}
                >
                    <Text style={styles.sendButtonText}>Send</Text>
                </TouchableOpacity>
            </View>
        </View>
    );
};

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#f8f9fa'
    },
    header: {
        backgroundColor: '#FF6B35',
        padding: 16,
        alignItems: 'center'
    },
    headerText: {
        color: 'white',
        fontSize: 18,
        fontWeight: 'bold'
    },
    messagesList: {
        flex: 1,
        padding: 16
    },
    messageBubble: {
        marginVertical: 4,
        padding: 12,
        borderRadius: 12,
        maxWidth: '80%'
    },
    userBubble: {
        alignSelf: 'flex-end',
        backgroundColor: '#FF6B35'
    },
    agentBubble: {
        alignSelf: 'flex-start',
        backgroundColor: '#e9ecef'
    },
    messageText: {
        fontSize: 16
    },
    userText: {
        color: 'white'
    },
    agentText: {
        color: '#2c3e50'
    },
    voiceIndicator: {
        fontSize: 12,
        marginTop: 4
    },
    inputContainer: {
        flexDirection: 'row',
        padding: 16,
        backgroundColor: 'white',
        alignItems: 'center'
    },
    voiceButton: {
        width: 44,
        height: 44,
        borderRadius: 22,
        backgroundColor: '#FF6B35',
        justifyContent: 'center',
        alignItems: 'center',
        marginRight: 8
    },
    recording: {
        backgroundColor: '#e74c3c'
    },
    voiceButtonText: {
        fontSize: 20
    },
    textInput: {
        flex: 1,
        borderWidth: 1,
        borderColor: '#ddd',
        borderRadius: 22,
        paddingHorizontal: 16,
        paddingVertical: 8,
        marginRight: 8
    },
    sendButton: {
        backgroundColor: '#FF6B35',
        borderRadius: 22,
        paddingHorizontal: 16,
        paddingVertical: 8
    },
    sendButtonText: {
        color: 'white',
        fontWeight: 'bold'
    }
});

export default GhostVoiceChatWidget;
"""

# ================================
# DEMO FUNCTIONS
# ================================

async def demo_ai_chat_agent():
    """Demonstrate AI chat agent capabilities"""
    print("🤖 AI Chat Agent Demo")
    print("=" * 50)
    
    # Initialize chat agent
    chat_agent = AIChatAgent()
    
    # Create sample menu
    sample_menu = [
        MenuItem(
            item_id="burger_001",
            name="Classic Burger",
            description="Juicy beef patty with lettuce, tomato, and our special sauce",
            price=8.99,
            category="Burgers",
            popularity_score=0.85,
            dietary_tags=["beef"]
        ),
        MenuItem(
            item_id="pizza_001",
            name="Margherita Pizza",
            description="Fresh mozzarella, tomato sauce, and basil on crispy crust",
            price=12.99,
            category="Pizza",
            popularity_score=0.92,
            dietary_tags=["vegetarian"]
        ),
        MenuItem(
            item_id="fries_001",
            name="French Fries",
            description="Golden crispy fries with sea salt",
            price=3.99,
            category="Sides",
            popularity_score=0.78,
            dietary_tags=["vegetarian", "vegan"]
        )
    ]
    
    chat_agent.load_menu(sample_menu)
    print(f"✅ Loaded {len(sample_menu)} menu items")
    
    # Start chat session
    print("\n1. Starting Chat Session...")
    session = await chat_agent.start_session(
        customer_id="demo_customer_123",
        restaurant_id="demo_restaurant_456",
        app_id="demo_mobile_app",
        customer_preferences={"name": "John", "dietary": ["vegetarian"]}
    )
    
    print(f"   Session ID: {session.session_id}")
    print(f"   Welcome Message: {session.messages[0].content['text']}")
    
    # Simulate voice order
    print("\n2. Processing Voice Order...")
    voice_order = "I want a large pizza and some fries"
    
    response = await chat_agent.process_message(
        session.session_id,
        voice_order,
        MessageType.VOICE
    )
    
    print(f"   Voice Input: '{voice_order}'")
    print(f"   Response: {response['response']['content']['text']}")
    print(f"   Order Items: {len(response['order_summary']['items'])}")
    
    # Test menu viewing
    print("\n3. Menu Viewing...")
    menu_response = await chat_agent.process_message(
        session.session_id,
        "show me the menu",
        MessageType.TEXT
    )
    
    print(f"   Menu Request Response: {menu_response['response']['content']['text']}")
    print(f"   Menu Categories: {len(menu_response['response']['content']['cards'])}")
    
    # Test recommendations
    print("\n4. Recommendations...")
    rec_response = await chat_agent.process_message(
        session.session_id,
        "what do you recommend",
        MessageType.TEXT
    )
    
    print(f"   Recommendation Response: {rec_response['response']['content']['text']}")
    recommendations = rec_response['response']['content'].get('recommendations', [])
    print(f"   Recommended Items: {[item['name'] for item in recommendations]}")
    
    # Session analytics
    print("\n5. Session Analytics:")
    analytics = chat_agent.get_session_analytics(session.session_id)
    print(f"   Duration: {analytics['duration_seconds']:.1f} seconds")
    print(f"   Total Messages: {analytics['total_messages']}")
    print(f"   Voice Usage Rate: {analytics['voice_usage_rate']:.1%}")
    print(f"   Order Value: ${analytics['order_value']:.2f}")
    print(f"   Conversion Stage: {analytics['conversion_stage']}")
    
    # Mobile SDK demo
    print("\n6. Mobile SDK Configuration:")
    sdk = MobileAppChatSDK("demo_api_key", "demo_restaurant")
    widget_config = sdk.initialize_widget_config()
    
    print(f"   Widget ID: {widget_config['widget_id']}")
    print(f"   Primary Color: {widget_config['appearance']['primary_color']}")
    print(f"   Voice Input Enabled: {widget_config['features']['voice_input']}")
    print(f"   Session Timeout: {widget_config['behavior']['session_timeout_minutes']} minutes")
    
    print("\n✅ AI Chat Agent Demonstrated!")
    print("   - Natural language voice ordering")
    print("   - Intelligent menu browsing")
    print("   - Smart recommendations")
    print("   - Mobile app integration SDK")
    print("   - Real-time conversation analytics")
    print("   - React Native component")

if __name__ == "__main__":
    asyncio.run(demo_ai_chat_agent())