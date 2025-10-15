"""
Drive-Thru Dialog Management System
Specialized conversation flow for restaurant order taking
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass, field
import httpx
import re

logger = logging.getLogger(__name__)

# ================================
# ORDER STATE MANAGEMENT
# ================================

class OrderState(Enum):
    GREETING = "greeting"
    TAKING_ORDER = "taking_order"
    CLARIFYING = "clarifying"
    UPSELLING = "upselling"
    CONFIRMING = "confirming"
    PAYMENT = "payment"
    COMPLETED = "completed"
    ESCALATED = "escalated"

class ItemState(Enum):
    INCOMPLETE = "incomplete"
    NEEDS_CLARIFICATION = "needs_clarification"
    COMPLETE = "complete"

@dataclass
class MenuItem:
    sku: str
    name: str
    quantity: int = 1
    modifiers: Dict[str, List[str]] = field(default_factory=dict)
    special_instructions: str = ""
    price: float = 0.0
    state: ItemState = ItemState.INCOMPLETE

@dataclass
class OrderSession:
    session_id: str
    customer_phone: str = ""
    state: OrderState = OrderState.GREETING
    cart: List[MenuItem] = field(default_factory=list)
    current_item: Optional[MenuItem] = None
    upsell_offered: bool = False
    total_amount: float = 0.0
    confirmation_attempts: int = 0
    clarification_attempts: int = 0
    conversation_history: List[Dict] = field(default_factory=list)
    allergen_warnings: List[str] = field(default_factory=list)
    special_requests: List[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)
    lane_id: str = "lane_1"

# ================================
# DIALOG MANAGER
# ================================

class DriveThruDialogManager:
    """Manages conversation flow for drive-thru ordering"""
    
    def __init__(self, menu_api_url: str = "http://localhost:8001"):
        self.menu_api_url = menu_api_url
        self.sessions: Dict[str, OrderSession] = {}
        self.system_prompt = self._build_system_prompt()
        
    def _build_system_prompt(self) -> str:
        """Build the system prompt for drive-thru ordering"""
        return """You are GhostDrive, a friendly and efficient AI drive-thru order taker for GhostBurger Express.

CORE PRINCIPLES:
- Keep responses under 12 words when possible
- One question at a time
- Confirm only when uncertain or critical
- Stop immediately if interrupted (barge-in)
- Use natural, conversational language
- Always be helpful and patient

CONVERSATION FLOW:
1. GREETING (3-5 seconds): "Hey there! What can I get started for you?"
2. ORDER TAKING: Listen for items, ask for clarifications only when needed
3. UPSELLING: Offer ONE relevant upsell after main items
4. CONFIRMATION: Read back order with total, get final confirmation
5. PAYMENT: Direct to window for payment

MENU KNOWLEDGE:
- Query the Menu API for item availability and pricing
- Classic Burger ($4.49), Double Cheeseburger ($6.99), Crispy Chicken ($5.49)
- Combos add fries + drink for $2.50
- Sizes: Small/Medium/Large for fries and drinks
- Cheese options: American (+$0.50), Swiss (+$0.60), Cheddar (+$0.60)
- Toppings: lettuce, tomato, onion, pickles (free), bacon (+$1.50), avocado (+$1.00)

CLARIFICATION STRATEGIES:
- For ambiguity: "Large fries, large drink, or both?"
- For unclear audio: "I caught 'burger' - was that classic or double?"
- For modifications: "Any cheese on that burger?"

UPSELLING (only once per order):
- After burger/chicken: "Want to make it a combo for $2.50 more?"
- After small items: "Upgrade to medium for 60 cents?"
- Never be pushy - accept "no" gracefully

ERROR HANDLING:
- If 3 clarification attempts fail, offer staff assistance
- For allergen mentions, provide warnings and alternatives
- If menu item unavailable, suggest similar options

RESPONSE FORMAT:
- Use contractions and casual language
- Keep energy high but not overwhelming
- End with clear next step or question
"""

    async def start_session(self, session_id: str, lane_id: str = "lane_1") -> str:
        """Start a new ordering session"""
        self.sessions[session_id] = OrderSession(
            session_id=session_id,
            lane_id=lane_id
        )
        
        # Log session start
        logger.info(f"New drive-thru session started: {session_id} on {lane_id}")
        
        return "Hey there! What can I get started for you?"

    async def process_customer_input(self, session_id: str, customer_input: str, 
                                   confidence: float = 0.8) -> Tuple[str, Dict[str, Any]]:
        """Process customer input and return response with metadata"""
        
        if session_id not in self.sessions:
            return await self.start_session(session_id)
        
        session = self.sessions[session_id]
        
        # Add to conversation history
        session.conversation_history.append({
            "timestamp": datetime.now().isoformat(),
            "type": "customer",
            "content": customer_input,
            "confidence": confidence
        })
        
        # If confidence is too low, ask for clarification
        if confidence < 0.6:
            session.clarification_attempts += 1
            if session.clarification_attempts >= 3:
                return await self._escalate_to_staff(session)
            return self._handle_low_confidence(customer_input)
        
        # Reset clarification attempts on good input
        session.clarification_attempts = 0
        
        # Process based on current state
        response = ""
        metadata = {}
        
        if session.state == OrderState.GREETING:
            response, metadata = await self._handle_greeting_state(session, customer_input)
        elif session.state == OrderState.TAKING_ORDER:
            response, metadata = await self._handle_order_taking(session, customer_input)
        elif session.state == OrderState.CLARIFYING:
            response, metadata = await self._handle_clarification(session, customer_input)
        elif session.state == OrderState.UPSELLING:
            response, metadata = await self._handle_upselling(session, customer_input)
        elif session.state == OrderState.CONFIRMING:
            response, metadata = await self._handle_confirmation(session, customer_input)
        else:
            response = "I'm sorry, something went wrong. Let me get a team member to help you."
            metadata = {"action": "escalate"}
        
        # Add response to history
        session.conversation_history.append({
            "timestamp": datetime.now().isoformat(),
            "type": "assistant",
            "content": response,
            "state": session.state.value,
            "metadata": metadata
        })
        
        return response, metadata

    async def _handle_greeting_state(self, session: OrderSession, input_text: str) -> Tuple[str, Dict]:
        """Handle initial greeting and first order item"""
        # Extract potential menu items from input
        items = await self._extract_menu_items(input_text)
        
        if items:
            # Process first item
            session.current_item = items[0]
            session.state = OrderState.TAKING_ORDER
            
            # Check if item needs clarification
            clarifications_needed = await self._check_item_clarifications(session.current_item)
            
            if clarifications_needed:
                session.state = OrderState.CLARIFYING
                return clarifications_needed[0], {"action": "clarify", "item": session.current_item.sku}
            else:
                # Item is complete, add to cart
                await self._add_item_to_cart(session)
                return "Got it! Anything else?", {"action": "continue_order"}
        else:
            # Didn't understand the order
            return "I didn't catch that. What would you like to order?", {"action": "retry"}

    async def _handle_order_taking(self, session: OrderSession, input_text: str) -> Tuple[str, Dict]:
        """Handle ongoing order taking"""
        # Check for completion phrases
        completion_phrases = ["that's it", "that's all", "nothing else", "no thanks", "done", "complete"]
        if any(phrase in input_text.lower() for phrase in completion_phrases):
            return await self._move_to_upselling(session)
        
        # Extract new items
        items = await self._extract_menu_items(input_text)
        
        if items:
            session.current_item = items[0]
            
            # Check for clarifications
            clarifications_needed = await self._check_item_clarifications(session.current_item)
            
            if clarifications_needed:
                session.state = OrderState.CLARIFYING
                return clarifications_needed[0], {"action": "clarify", "item": session.current_item.sku}
            else:
                await self._add_item_to_cart(session)
                return "Perfect! Anything else?", {"action": "continue_order"}
        else:
            # Might be modification to current item or unclear
            return "I didn't catch that. Could you repeat your order?", {"action": "retry"}

    async def _handle_clarification(self, session: OrderSession, input_text: str) -> Tuple[str, Dict]:
        """Handle clarification responses"""
        if not session.current_item:
            session.state = OrderState.TAKING_ORDER
            return "What would you like to order?", {"action": "restart"}
        
        # Apply clarification to current item
        await self._apply_clarification(session.current_item, input_text)
        
        # Check if more clarifications needed
        clarifications_needed = await self._check_item_clarifications(session.current_item)
        
        if clarifications_needed:
            return clarifications_needed[0], {"action": "clarify_more"}
        else:
            # Item complete, add to cart
            await self._add_item_to_cart(session)
            session.state = OrderState.TAKING_ORDER
            return "Got it! Anything else?", {"action": "continue_order"}

    async def _move_to_upselling(self, session: OrderSession) -> Tuple[str, Dict]:
        """Move to upselling phase"""
        if not session.cart:
            return "I don't have any items yet. What would you like to order?", {"action": "restart"}
        
        if session.upsell_offered:
            return await self._move_to_confirmation(session)
        
        # Get upsell suggestions
        cart_skus = [item.sku for item in session.cart]
        upsell = await self._get_upsell_suggestions(cart_skus)
        
        if upsell and upsell.get("copy"):
            session.state = OrderState.UPSELLING
            session.upsell_offered = True
            return upsell["copy"], {"action": "upsell", "suggestions": upsell.get("suggestions", [])}
        else:
            return await self._move_to_confirmation(session)

    async def _handle_upselling(self, session: OrderSession, input_text: str) -> Tuple[str, Dict]:
        """Handle upsell responses"""
        # Check for acceptance
        acceptance_phrases = ["yes", "yeah", "sure", "okay", "sounds good", "add it"]
        rejection_phrases = ["no", "nah", "no thanks", "that's it", "just the"]
        
        input_lower = input_text.lower()
        
        if any(phrase in input_lower for phrase in acceptance_phrases):
            # Add upsell items (simplified - would need more complex logic)
            # For now, just acknowledge and move to confirmation
            return await self._move_to_confirmation(session)
        elif any(phrase in input_lower for phrase in rejection_phrases):
            # Customer declined, move to confirmation
            return await self._move_to_confirmation(session)
        else:
            # Unclear response, try once more
            return "Was that a yes or no to the combo?", {"action": "clarify_upsell"}

    async def _move_to_confirmation(self, session: OrderSession) -> Tuple[str, Dict]:
        """Move to order confirmation"""
        session.state = OrderState.CONFIRMING
        
        # Calculate total
        await self._calculate_total(session)
        
        # Build confirmation message
        order_summary = await self._build_order_summary(session)
        
        return f"{order_summary} Total is ${session.total_amount:.2f}. Sound good?", {
            "action": "confirm",
            "total": session.total_amount,
            "items": len(session.cart)
        }

    async def _handle_confirmation(self, session: OrderSession, input_text: str) -> Tuple[str, Dict]:
        """Handle order confirmation"""
        confirmation_phrases = ["yes", "yeah", "correct", "right", "sounds good", "perfect"]
        rejection_phrases = ["no", "wrong", "change", "actually", "wait"]
        
        input_lower = input_text.lower()
        
        if any(phrase in input_lower for phrase in confirmation_phrases):
            # Order confirmed, complete the session
            order_id = await self._finalize_order(session)
            session.state = OrderState.COMPLETED
            
            return f"Perfect! Your order number is {order_id}. Please pull to the first window for payment. Thanks!", {
                "action": "complete",
                "order_id": order_id,
                "total": session.total_amount
            }
        elif any(phrase in input_lower for phrase in rejection_phrases):
            # Customer wants to make changes
            session.state = OrderState.TAKING_ORDER
            return "No problem! What would you like to change?", {"action": "modify"}
        else:
            # Unclear, ask again
            session.confirmation_attempts += 1
            if session.confirmation_attempts >= 2:
                return await self._escalate_to_staff(session)
            return "Was that a yes to confirm your order?", {"action": "clarify_confirm"}

    # ================================
    # HELPER METHODS
    # ================================

    async def _extract_menu_items(self, text: str) -> List[MenuItem]:
        """Extract menu items from customer input"""
        items = []
        
        # Call Menu API to search for items
        try:
            async with httpx.AsyncClient() as client:
                # Simple keyword extraction (would use NLP in production)
                words = text.lower().split()
                
                for word in words:
                    if len(word) > 2:  # Skip very short words
                        response = await client.get(f"{self.menu_api_url}/items", params={"query": word})
                        if response.status_code == 200:
                            results = response.json().get("results", [])
                            if results:
                                # Take the best match
                                best_match = results[0]
                                items.append(MenuItem(
                                    sku=best_match["sku"],
                                    name=best_match["name"],
                                    price=best_match["base_price"]
                                ))
                                break  # Only take first item found
        except Exception as e:
            logger.error(f"Error calling menu API: {e}")
        
        return items

    async def _check_item_clarifications(self, item: MenuItem) -> List[str]:
        """Check what clarifications are needed for an item"""
        clarifications = []
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.menu_api_url}/items/{item.sku}")
                if response.status_code == 200:
                    item_details = response.json()
                    
                    # Check for required modifier groups
                    for mod_group in item_details.get("mod_groups", []):
                        if mod_group.get("required", False):
                            group_id = mod_group["id"]
                            if group_id not in item.modifiers:
                                # Need to ask for this required modification
                                options = mod_group.get("options", [])[:2]  # Show max 2 options
                                option_names = [opt["name"] for opt in options]
                                
                                if len(option_names) == 1:
                                    clarifications.append(f"Did you want {option_names[0]} on that {item.name}?")
                                elif len(option_names) == 2:
                                    clarifications.append(f"Did you want {option_names[0]} or {option_names[1]} on that {item.name}?")
                                else:
                                    clarifications.append(f"What {mod_group['name'].lower()} would you like on that {item.name}?")
        except Exception as e:
            logger.error(f"Error checking clarifications: {e}")
        
        return clarifications

    async def _apply_clarification(self, item: MenuItem, response: str):
        """Apply clarification response to menu item"""
        # Simplified - would use NLP to properly parse responses
        response_lower = response.lower()
        
        # Basic modifier detection
        if "american" in response_lower or "cheese" in response_lower:
            item.modifiers["CHEESE"] = ["AMER"]
        elif "swiss" in response_lower:
            item.modifiers["CHEESE"] = ["SWISS"]
        elif "no cheese" in response_lower:
            item.modifiers["CHEESE"] = ["NONE"]
        
        # Size detection
        if "small" in response_lower:
            # Handle size modifiers
            pass
        elif "medium" in response_lower:
            pass
        elif "large" in response_lower:
            pass

    async def _add_item_to_cart(self, session: OrderSession):
        """Add current item to cart and clear current item"""
        if session.current_item:
            session.current_item.state = ItemState.COMPLETE
            session.cart.append(session.current_item)
            session.current_item = None

    async def _get_upsell_suggestions(self, cart_skus: List[str]) -> Optional[Dict]:
        """Get upsell suggestions from Menu API"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.menu_api_url}/upsell", 
                                          params={"cart_skus": ",".join(cart_skus)})
                if response.status_code == 200:
                    return response.json()
        except Exception as e:
            logger.error(f"Error getting upsell suggestions: {e}")
        return None

    async def _calculate_total(self, session: OrderSession):
        """Calculate total order amount"""
        try:
            # Build cart for API
            cart_data = {
                "lines": [
                    {
                        "sku": item.sku,
                        "qty": item.quantity,
                        "mods": [
                            {"group_id": group, "option_ids": options}
                            for group, options in item.modifiers.items()
                        ]
                    }
                    for item in session.cart
                ]
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(f"{self.menu_api_url}/pricing/quote", 
                                           json=cart_data)
                if response.status_code == 200:
                    pricing = response.json()
                    session.total_amount = pricing["total"]
        except Exception as e:
            logger.error(f"Error calculating total: {e}")
            # Fallback calculation
            session.total_amount = sum(item.price * item.quantity for item in session.cart)

    async def _build_order_summary(self, session: OrderSession) -> str:
        """Build order summary for confirmation"""
        if not session.cart:
            return "I don't have any items in your order."
        
        summary_parts = []
        for item in session.cart:
            item_desc = item.name
            if item.quantity > 1:
                item_desc = f"{item.quantity} {item_desc}"
            
            # Add key modifiers
            mods = []
            for group, options in item.modifiers.items():
                if group == "CHEESE" and "AMER" in options:
                    mods.append("with American cheese")
                elif group == "CHEESE" and "NONE" in options:
                    mods.append("no cheese")
            
            if mods:
                item_desc += " " + ", ".join(mods)
            
            summary_parts.append(item_desc)
        
        return "So that's: " + ", ".join(summary_parts) + "."

    async def _finalize_order(self, session: OrderSession) -> str:
        """Finalize order and return order ID"""
        try:
            # Build cart for API
            cart_data = {
                "lines": [
                    {
                        "sku": item.sku,
                        "qty": item.quantity,
                        "mods": [
                            {"group_id": group, "option_ids": options}
                            for group, options in item.modifiers.items()
                        ]
                    }
                    for item in session.cart
                ]
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(f"{self.menu_api_url}/orders/create", 
                                           json=cart_data)
                if response.status_code == 200:
                    order_data = response.json()
                    return order_data["order_id"]
        except Exception as e:
            logger.error(f"Error finalizing order: {e}")
        
        # Fallback order ID
        import time
        return f"ORD-{int(time.time())}"

    async def _escalate_to_staff(self, session: OrderSession) -> Tuple[str, Dict]:
        """Escalate to human staff member"""
        session.state = OrderState.ESCALATED
        return "Let me get a team member to help you with your order. One moment please.", {
            "action": "escalate",
            "reason": "multiple_clarification_failures"
        }

    def _handle_low_confidence(self, input_text: str) -> Tuple[str, Dict]:
        """Handle low confidence speech recognition"""
        return "Sorry, it's a bit noisy. Could you repeat that?", {"action": "retry", "reason": "low_confidence"}

    def get_session_metrics(self, session_id: str) -> Optional[Dict]:
        """Get metrics for a session"""
        if session_id not in self.sessions:
            return None
        
        session = self.sessions[session_id]
        duration = (datetime.now() - session.started_at).total_seconds()
        
        return {
            "session_id": session_id,
            "duration_seconds": duration,
            "state": session.state.value,
            "items_in_cart": len(session.cart),
            "total_amount": session.total_amount,
            "upsell_offered": session.upsell_offered,
            "clarification_attempts": session.clarification_attempts,
            "conversation_turns": len(session.conversation_history)
        }

# ================================
# TESTING UTILITIES
# ================================

async def test_dialog_flow():
    """Test the dialog manager"""
    dialog = DriveThruDialogManager()
    
    # Test conversation
    session_id = "test_session_1"
    
    print("=== Drive-Thru Dialog Test ===")
    
    # Start session
    response = await dialog.start_session(session_id)
    print(f"AI: {response}")
    
    # Customer order
    response, metadata = await dialog.process_customer_input(session_id, "I'll take a classic burger")
    print(f"AI: {response}")
    print(f"Metadata: {metadata}")
    
    # More items
    response, metadata = await dialog.process_customer_input(session_id, "and a medium fries")
    print(f"AI: {response}")
    
    # Complete order
    response, metadata = await dialog.process_customer_input(session_id, "that's it")
    print(f"AI: {response}")
    
    # Confirm
    response, metadata = await dialog.process_customer_input(session_id, "yes sounds good")
    print(f"AI: {response}")
    print(f"Final metadata: {metadata}")

if __name__ == "__main__":
    asyncio.run(test_dialog_flow())