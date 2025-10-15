"""
Drive-Thru Order Management System
Complete order lifecycle management with validation, staff overrides, and error handling
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import uuid
import httpx

from drive_thru_dialog import DriveThruDialogManager, OrderSession, OrderState
from pos_integration import POSManager, POSOrder, OrderStatus as POSOrderStatus

logger = logging.getLogger(__name__)

# ================================
# ORDER MANAGEMENT MODELS
# ================================

class OrderManagementState(Enum):
    ACTIVE = "active"
    PENDING_STAFF = "pending_staff"
    STAFF_OVERRIDE = "staff_override"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"

class StaffAction(Enum):
    TAKE_OVER = "take_over"
    ASSIST = "assist"
    CANCEL_ORDER = "cancel_order"
    MODIFY_ORDER = "modify_order"
    APPROVE_ORDER = "approve_order"
    VOID_ORDER = "void_order"

@dataclass
class OrderValidationResult:
    """Result of order validation"""
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    required_actions: List[str] = field(default_factory=list)

@dataclass
class OrderAlert:
    """Alert for staff attention"""
    id: str
    type: str
    message: str
    priority: str  # "low", "medium", "high", "critical"
    created_at: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    resolved: bool = False

@dataclass
class StaffOverride:
    """Staff override action"""
    id: str
    staff_id: str
    action: StaffAction
    reason: str
    original_value: Any = None
    new_value: Any = None
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class ManagedOrder:
    """Complete order with management metadata"""
    session_id: str
    lane_id: str
    dialog_session: OrderSession
    pos_order: Optional[POSOrder] = None
    management_state: OrderManagementState = OrderManagementState.ACTIVE
    validation_results: List[OrderValidationResult] = field(default_factory=list)
    alerts: List[OrderAlert] = field(default_factory=list)
    staff_overrides: List[StaffOverride] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    
    # Performance metrics
    first_item_time: Optional[datetime] = None
    upsell_response_time: Optional[datetime] = None
    confirmation_time: Optional[datetime] = None
    total_duration: Optional[float] = None

# ================================
# ORDER MANAGER
# ================================

class DriveThruOrderManager:
    """Complete order management system for drive-thru operations"""
    
    def __init__(self, 
                 menu_api_url: str = "http://localhost:8001",
                 pos_system: str = "mock",
                 pos_config: Dict[str, Any] = None):
        
        self.menu_api_url = menu_api_url
        self.dialog_manager = DriveThruDialogManager(menu_api_url)
        
        # POS integration
        self.pos_manager = POSManager(pos_system, pos_config or {})
        
        # Active orders
        self.active_orders: Dict[str, ManagedOrder] = {}
        
        # Staff interface callbacks
        self.staff_alert_callback: Optional[Callable[[OrderAlert], None]] = None
        self.order_update_callback: Optional[Callable[[ManagedOrder], None]] = None
        
        # Validation rules
        self.validation_rules = self._init_validation_rules()
        
        # Auto-completion settings
        self.auto_completion_enabled = True
        self.max_order_duration = timedelta(minutes=10)  # Auto-timeout after 10 minutes
        
    async def initialize(self):
        """Initialize the order manager"""
        await self.pos_manager.initialize()
        logger.info("DriveThruOrderManager initialized")
    
    async def cleanup(self):
        """Cleanup resources"""
        await self.pos_manager.cleanup()
        logger.info("DriveThruOrderManager cleaned up")
    
    async def start_order(self, session_id: str, lane_id: str, 
                         customer_phone: str = "") -> Tuple[str, Dict[str, Any]]:
        """Start a new order session"""
        try:
            # Start dialog session
            initial_response = await self.dialog_manager.start_session(session_id, lane_id)
            
            # Create managed order
            dialog_session = self.dialog_manager.sessions[session_id]
            dialog_session.customer_phone = customer_phone
            
            managed_order = ManagedOrder(
                session_id=session_id,
                lane_id=lane_id,
                dialog_session=dialog_session
            )
            
            self.active_orders[session_id] = managed_order
            
            logger.info(f"Started order session {session_id} on {lane_id}")
            
            return initial_response, {
                "session_id": session_id,
                "lane_id": lane_id,
                "status": "started"
            }
            
        except Exception as e:
            logger.error(f"Error starting order {session_id}: {e}")
            return "I'm sorry, there's a technical issue. Let me get someone to help you.", {
                "error": str(e),
                "action": "escalate"
            }
    
    async def process_customer_input(self, session_id: str, customer_input: str, 
                                   confidence: float = 0.8) -> Tuple[str, Dict[str, Any]]:
        """Process customer input with full order management"""
        
        if session_id not in self.active_orders:
            return await self.start_order(session_id, "lane_1")
        
        managed_order = self.active_orders[session_id]
        
        try:
            # Update timing metrics
            await self._update_timing_metrics(managed_order)
            
            # Process through dialog manager
            response, metadata = await self.dialog_manager.process_customer_input(
                session_id, customer_input, confidence
            )
            
            # Update managed order
            managed_order.updated_at = datetime.now()
            
            # Handle state transitions
            await self._handle_state_transition(managed_order, metadata)
            
            # Validate order if needed
            if managed_order.dialog_session.state in [OrderState.CONFIRMING, OrderState.COMPLETED]:
                validation_result = await self._validate_order(managed_order)
                managed_order.validation_results.append(validation_result)
                
                if not validation_result.is_valid:
                    await self._handle_validation_failure(managed_order, validation_result)
            
            # Check for automatic escalation conditions
            await self._check_escalation_conditions(managed_order)
            
            # Notify staff if needed
            await self._notify_staff_if_needed(managed_order)
            
            return response, {
                **metadata,
                "order_state": managed_order.management_state.value,
                "has_alerts": len(managed_order.alerts) > 0
            }
            
        except Exception as e:
            logger.error(f"Error processing input for {session_id}: {e}")
            await self._create_alert(managed_order, "system_error", 
                                   f"Error processing customer input: {e}", "high")
            return "I'm having trouble understanding. Let me get someone to help you.", {
                "error": str(e),
                "action": "escalate"
            }
    
    async def staff_action(self, session_id: str, staff_id: str, 
                          action: StaffAction, data: Dict[str, Any] = None) -> bool:
        """Handle staff override or assistance action"""
        
        if session_id not in self.active_orders:
            logger.warning(f"Staff action on non-existent order: {session_id}")
            return False
        
        managed_order = self.active_orders[session_id]
        data = data or {}
        
        try:
            override = StaffOverride(
                id=str(uuid.uuid4()),
                staff_id=staff_id,
                action=action,
                reason=data.get("reason", ""),
                original_value=data.get("original_value"),
                new_value=data.get("new_value")
            )
            
            managed_order.staff_overrides.append(override)
            managed_order.updated_at = datetime.now()
            
            if action == StaffAction.TAKE_OVER:
                managed_order.management_state = OrderManagementState.STAFF_OVERRIDE
                managed_order.dialog_session.state = OrderState.ESCALATED
                
            elif action == StaffAction.CANCEL_ORDER:
                await self._cancel_order(managed_order, data.get("reason", "Staff cancellation"))
                
            elif action == StaffAction.MODIFY_ORDER:
                await self._modify_order(managed_order, data.get("modifications", []))
                
            elif action == StaffAction.APPROVE_ORDER:
                await self._approve_order(managed_order)
                
            elif action == StaffAction.VOID_ORDER:
                await self._void_order(managed_order, data.get("reason", "Staff void"))
            
            logger.info(f"Staff action {action.value} by {staff_id} on order {session_id}")
            
            # Mark relevant alerts as resolved
            for alert in managed_order.alerts:
                if not alert.resolved and alert.type in ["escalation_needed", "validation_failed"]:
                    alert.resolved = True
                    alert.acknowledged = True
            
            return True
            
        except Exception as e:
            logger.error(f"Error handling staff action: {e}")
            return False
    
    async def get_order_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get complete order status"""
        if session_id not in self.active_orders:
            return None
        
        managed_order = self.active_orders[session_id]
        
        # Calculate metrics
        duration = (datetime.now() - managed_order.created_at).total_seconds()
        
        return {
            "session_id": session_id,
            "lane_id": managed_order.lane_id,
            "management_state": managed_order.management_state.value,
            "dialog_state": managed_order.dialog_session.state.value,
            "created_at": managed_order.created_at.isoformat(),
            "duration_seconds": duration,
            "cart_items": len(managed_order.dialog_session.cart),
            "total_amount": managed_order.dialog_session.total_amount,
            "alerts": [
                {
                    "id": alert.id,
                    "type": alert.type,
                    "message": alert.message,
                    "priority": alert.priority,
                    "acknowledged": alert.acknowledged,
                    "resolved": alert.resolved
                }
                for alert in managed_order.alerts
            ],
            "staff_overrides": [
                {
                    "staff_id": override.staff_id,
                    "action": override.action.value,
                    "reason": override.reason,
                    "timestamp": override.timestamp.isoformat()
                }
                for override in managed_order.staff_overrides
            ],
            "pos_order_id": managed_order.pos_order.id if managed_order.pos_order else None,
            "pos_status": managed_order.pos_order.status.value if managed_order.pos_order else None
        }
    
    async def get_active_orders(self) -> List[Dict[str, Any]]:
        """Get all active orders for staff dashboard"""
        active = []
        
        for session_id, managed_order in self.active_orders.items():
            if managed_order.management_state in [OrderManagementState.ACTIVE, 
                                                OrderManagementState.PENDING_STAFF,
                                                OrderManagementState.STAFF_OVERRIDE]:
                
                order_status = await self.get_order_status(session_id)
                if order_status:
                    active.append(order_status)
        
        # Sort by priority (alerts) and creation time
        active.sort(key=lambda x: (
            -len([a for a in x["alerts"] if not a["resolved"]]),  # Unresolved alerts first
            x["created_at"]  # Then by creation time
        ))
        
        return active
    
    # ================================
    # PRIVATE METHODS
    # ================================
    
    def _init_validation_rules(self) -> Dict[str, Callable]:
        """Initialize order validation rules"""
        return {
            "minimum_order": self._validate_minimum_order,
            "required_modifiers": self._validate_required_modifiers,
            "allergen_warnings": self._validate_allergen_warnings,
            "inventory_check": self._validate_inventory,
            "pricing_verification": self._validate_pricing
        }
    
    async def _update_timing_metrics(self, managed_order: ManagedOrder):
        """Update performance timing metrics"""
        session = managed_order.dialog_session
        
        # First item time
        if not managed_order.first_item_time and len(session.cart) > 0:
            managed_order.first_item_time = datetime.now()
        
        # Upsell response time
        if not managed_order.upsell_response_time and session.upsell_offered:
            managed_order.upsell_response_time = datetime.now()
        
        # Confirmation time
        if not managed_order.confirmation_time and session.state == OrderState.CONFIRMING:
            managed_order.confirmation_time = datetime.now()
    
    async def _handle_state_transition(self, managed_order: ManagedOrder, metadata: Dict[str, Any]):
        """Handle order state transitions"""
        session = managed_order.dialog_session
        
        if session.state == OrderState.COMPLETED and not managed_order.pos_order:
            # Order completed, create POS order
            await self._create_pos_order(managed_order)
        
        elif metadata.get("action") == "escalate":
            managed_order.management_state = OrderManagementState.PENDING_STAFF
            await self._create_alert(managed_order, "escalation_needed", 
                                   "Customer needs staff assistance", "high")
    
    async def _create_pos_order(self, managed_order: ManagedOrder):
        """Create POS order from dialog session"""
        try:
            session = managed_order.dialog_session
            
            # Build cart data
            cart_data = {
                "lines": [
                    {
                        "sku": item.sku,
                        "name": item.name,
                        "qty": item.quantity,
                        "unit_price": item.price,
                        "mods": [
                            {"group_id": group, "option_ids": options}
                            for group, options in item.modifiers.items()
                        ],
                        "special_instructions": item.special_instructions
                    }
                    for item in session.cart
                ]
            }
            
            # Customer info
            customer_info = {
                "phone": session.customer_phone,
                "order_type": "drive_thru"
            }
            
            # Create POS order
            pos_order = await self.pos_manager.create_drive_thru_order(
                cart_data, customer_info, managed_order.lane_id
            )
            
            managed_order.pos_order = pos_order
            
            # Finalize order (send to kitchen)
            await self.pos_manager.finalize_order(pos_order.id)
            
            logger.info(f"Created POS order {pos_order.id} for session {managed_order.session_id}")
            
        except Exception as e:
            logger.error(f"Error creating POS order: {e}")
            await self._create_alert(managed_order, "pos_error", 
                                   f"Failed to create POS order: {e}", "critical")
    
    async def _validate_order(self, managed_order: ManagedOrder) -> OrderValidationResult:
        """Run all validation rules on order"""
        result = OrderValidationResult(is_valid=True)
        
        for rule_name, rule_func in self.validation_rules.items():
            try:
                rule_result = await rule_func(managed_order)
                if not rule_result.is_valid:
                    result.is_valid = False
                    result.errors.extend(rule_result.errors)
                result.warnings.extend(rule_result.warnings)
                result.required_actions.extend(rule_result.required_actions)
            except Exception as e:
                logger.error(f"Validation rule {rule_name} failed: {e}")
                result.warnings.append(f"Validation rule {rule_name} could not be executed")
        
        return result
    
    async def _validate_minimum_order(self, managed_order: ManagedOrder) -> OrderValidationResult:
        """Validate minimum order amount"""
        result = OrderValidationResult(is_valid=True)
        
        min_order = 2.00  # $2.00 minimum
        if managed_order.dialog_session.total_amount < min_order:
            result.is_valid = False
            result.errors.append(f"Order below minimum ${min_order:.2f}")
        
        return result
    
    async def _validate_required_modifiers(self, managed_order: ManagedOrder) -> OrderValidationResult:
        """Validate all required modifiers are selected"""
        result = OrderValidationResult(is_valid=True)
        
        # This would check menu API for required modifiers
        # Simplified for demo
        return result
    
    async def _validate_allergen_warnings(self, managed_order: ManagedOrder) -> OrderValidationResult:
        """Check for allergen warnings"""
        result = OrderValidationResult(is_valid=True)
        
        # Check if customer mentioned allergies in conversation
        conversation_text = " ".join([
            msg["content"] for msg in managed_order.dialog_session.conversation_history
            if msg["type"] == "customer"
        ]).lower()
        
        allergen_keywords = ["allergy", "allergic", "peanut", "dairy", "gluten", "nuts"]
        if any(keyword in conversation_text for keyword in allergen_keywords):
            result.warnings.append("Customer mentioned allergies - verify order safety")
            result.required_actions.append("allergen_verification")
        
        return result
    
    async def _validate_inventory(self, managed_order: ManagedOrder) -> OrderValidationResult:
        """Check inventory availability"""
        result = OrderValidationResult(is_valid=True)
        
        # This would check with POS/inventory system
        # Simplified for demo
        return result
    
    async def _validate_pricing(self, managed_order: ManagedOrder) -> OrderValidationResult:
        """Verify pricing calculations"""
        result = OrderValidationResult(is_valid=True)
        
        # Would verify against menu API pricing
        # Simplified for demo
        return result
    
    async def _handle_validation_failure(self, managed_order: ManagedOrder, 
                                       validation_result: OrderValidationResult):
        """Handle order validation failures"""
        if validation_result.errors:
            await self._create_alert(managed_order, "validation_failed", 
                                   f"Order validation failed: {'; '.join(validation_result.errors)}", 
                                   "high")
            managed_order.management_state = OrderManagementState.PENDING_STAFF
        
        if "allergen_verification" in validation_result.required_actions:
            await self._create_alert(managed_order, "allergen_warning", 
                                   "Customer mentioned allergies - verification needed", "medium")
    
    async def _check_escalation_conditions(self, managed_order: ManagedOrder):
        """Check if order should be escalated to staff"""
        session = managed_order.dialog_session
        
        # Auto-escalate conditions
        if session.clarification_attempts >= 3:
            await self._create_alert(managed_order, "multiple_clarifications", 
                                   "Multiple clarification attempts - may need staff assistance", "medium")
        
        # Order duration too long
        duration = datetime.now() - managed_order.created_at
        if duration > self.max_order_duration:
            await self._create_alert(managed_order, "order_timeout", 
                                   "Order duration exceeded maximum time", "high")
            managed_order.management_state = OrderManagementState.PENDING_STAFF
    
    async def _create_alert(self, managed_order: ManagedOrder, alert_type: str, 
                          message: str, priority: str):
        """Create staff alert"""
        alert = OrderAlert(
            id=str(uuid.uuid4()),
            type=alert_type,
            message=message,
            priority=priority
        )
        
        managed_order.alerts.append(alert)
        
        # Notify staff callback
        if self.staff_alert_callback:
            self.staff_alert_callback(alert)
        
        logger.info(f"Created {priority} alert for {managed_order.session_id}: {message}")
    
    async def _notify_staff_if_needed(self, managed_order: ManagedOrder):
        """Check if staff should be notified of order updates"""
        if self.order_update_callback:
            # Notify on significant state changes
            if managed_order.management_state in [OrderManagementState.PENDING_STAFF, 
                                                OrderManagementState.ERROR]:
                self.order_update_callback(managed_order)
    
    async def _cancel_order(self, managed_order: ManagedOrder, reason: str):
        """Cancel an order"""
        managed_order.management_state = OrderManagementState.CANCELLED
        managed_order.completed_at = datetime.now()
        managed_order.dialog_session.state = OrderState.COMPLETED
        
        # Void POS order if exists
        if managed_order.pos_order:
            await self.pos_manager.adapter.void_order(managed_order.pos_order.id, reason)
        
        logger.info(f"Order {managed_order.session_id} cancelled: {reason}")
    
    async def _modify_order(self, managed_order: ManagedOrder, modifications: List[Dict[str, Any]]):
        """Apply modifications to order"""
        if managed_order.pos_order:
            await self.pos_manager.modify_order(managed_order.pos_order.id, modifications)
        
        # Update dialog session cart as needed
        # This would require more complex logic to sync with POS changes
        
        logger.info(f"Order {managed_order.session_id} modified")
    
    async def _approve_order(self, managed_order: ManagedOrder):
        """Staff approve order after validation issues"""
        managed_order.management_state = OrderManagementState.ACTIVE
        
        # Clear validation alerts
        for alert in managed_order.alerts:
            if alert.type in ["validation_failed", "allergen_warning"]:
                alert.resolved = True
                alert.acknowledged = True
        
        logger.info(f"Order {managed_order.session_id} approved by staff")
    
    async def _void_order(self, managed_order: ManagedOrder, reason: str):
        """Void an order"""
        managed_order.management_state = OrderManagementState.CANCELLED
        managed_order.completed_at = datetime.now()
        
        if managed_order.pos_order:
            await self.pos_manager.adapter.void_order(managed_order.pos_order.id, reason)
        
        logger.info(f"Order {managed_order.session_id} voided: {reason}")

# ================================
# TESTING
# ================================

async def test_order_management():
    """Test order management system"""
    print("=== Order Management Test ===")
    
    # Create order manager
    pos_config = {"tax_rate": 0.0825}
    order_manager = DriveThruOrderManager(pos_config=pos_config)
    await order_manager.initialize()
    
    # Start order
    session_id = "test_order_1"
    response, metadata = await order_manager.start_order(session_id, "lane_1", "+1234567890")
    print(f"Start: {response}")
    
    # Add items
    response, metadata = await order_manager.process_customer_input(session_id, "I'll take a classic burger")
    print(f"Item 1: {response}")
    
    response, metadata = await order_manager.process_customer_input(session_id, "with american cheese")
    print(f"Modifier: {response}")
    
    response, metadata = await order_manager.process_customer_input(session_id, "that's it")
    print(f"Complete: {response}")
    
    response, metadata = await order_manager.process_customer_input(session_id, "yes")
    print(f"Confirm: {response}")
    
    # Check final status
    status = await order_manager.get_order_status(session_id)
    print(f"Final status: {status}")
    
    await order_manager.cleanup()

if __name__ == "__main__":
    asyncio.run(test_order_management())