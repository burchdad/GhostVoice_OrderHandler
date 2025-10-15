"""
POS Integration Layer
Abstraction layer for Point of Sale systems (Toast, Aloha, Square, etc.)
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import httpx
import uuid

logger = logging.getLogger(__name__)

# ================================
# DATA MODELS
# ================================

class OrderStatus(Enum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    IN_KITCHEN = "in_kitchen"
    READY = "ready"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    VOIDED = "voided"

class PaymentStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"

@dataclass
class LineItem:
    id: str
    sku: str
    name: str
    quantity: int
    unit_price: float
    total_price: float
    modifiers: List[Dict[str, Any]] = field(default_factory=list)
    special_instructions: str = ""
    tax_amount: float = 0.0

@dataclass
class OrderTotals:
    subtotal: float
    tax: float
    discounts: float = 0.0
    tips: float = 0.0
    total: float = 0.0

@dataclass
class POSOrder:
    id: str
    external_id: Optional[str] = None  # POS system's internal ID
    status: OrderStatus = OrderStatus.DRAFT
    payment_status: PaymentStatus = PaymentStatus.PENDING
    line_items: List[LineItem] = field(default_factory=list)
    totals: OrderTotals = field(default_factory=lambda: OrderTotals(0, 0, 0, 0, 0))
    customer_info: Dict[str, Any] = field(default_factory=dict)
    location_info: Dict[str, Any] = field(default_factory=dict)
    special_instructions: str = ""
    estimated_ready_time: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

# ================================
# POS ADAPTER INTERFACE
# ================================

class POSAdapter(ABC):
    """Abstract base class for POS system adapters"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.is_connected = False
        
    @abstractmethod
    async def connect(self) -> bool:
        """Connect to the POS system"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """Disconnect from the POS system"""
        pass
    
    @abstractmethod
    async def create_order(self, order_data: Dict[str, Any]) -> POSOrder:
        """Create a new order in the POS system"""
        pass
    
    @abstractmethod
    async def add_line_item(self, order_id: str, line_item: Dict[str, Any]) -> LineItem:
        """Add a line item to an existing order"""
        pass
    
    @abstractmethod
    async def update_line_item(self, order_id: str, line_item_id: str, updates: Dict[str, Any]) -> LineItem:
        """Update an existing line item"""
        pass
    
    @abstractmethod
    async def remove_line_item(self, order_id: str, line_item_id: str) -> bool:
        """Remove a line item from an order"""
        pass
    
    @abstractmethod
    async def calculate_totals(self, order_id: str) -> OrderTotals:
        """Calculate order totals including tax and discounts"""
        pass
    
    @abstractmethod
    async def send_to_kitchen(self, order_id: str) -> bool:
        """Send order to kitchen display system (KDS)"""
        pass
    
    @abstractmethod
    async def void_order(self, order_id: str, reason: str = "") -> bool:
        """Void an order"""
        pass
    
    @abstractmethod
    async def get_order_status(self, order_id: str) -> Optional[POSOrder]:
        """Get current order status"""
        pass

# ================================
# MOCK POS ADAPTER (for testing)
# ================================

class MockPOSAdapter(POSAdapter):
    """Mock POS adapter for testing and development"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.orders: Dict[str, POSOrder] = {}
        self.kitchen_orders: List[str] = []  # Orders sent to kitchen
        
    async def connect(self) -> bool:
        """Connect to mock POS"""
        await asyncio.sleep(0.1)  # Simulate connection delay
        self.is_connected = True
        logger.info("Connected to Mock POS system")
        return True
    
    async def disconnect(self) -> bool:
        """Disconnect from mock POS"""
        self.is_connected = False
        logger.info("Disconnected from Mock POS system")
        return True
    
    async def create_order(self, order_data: Dict[str, Any]) -> POSOrder:
        """Create a new order in mock POS"""
        order_id = f"POS-{int(datetime.now().timestamp())}-{str(uuid.uuid4())[:8].upper()}"
        
        order = POSOrder(
            id=order_id,
            external_id=order_id,
            location_info=order_data.get("location_info", {}),
            customer_info=order_data.get("customer_info", {}),
            special_instructions=order_data.get("special_instructions", ""),
            metadata=order_data.get("metadata", {})
        )
        
        self.orders[order_id] = order
        logger.info(f"Created order {order_id} in Mock POS")
        
        return order
    
    async def add_line_item(self, order_id: str, line_item_data: Dict[str, Any]) -> LineItem:
        """Add line item to order"""
        if order_id not in self.orders:
            raise ValueError(f"Order {order_id} not found")
        
        order = self.orders[order_id]
        
        line_item = LineItem(
            id=f"LI-{len(order.line_items) + 1}",
            sku=line_item_data["sku"],
            name=line_item_data["name"],
            quantity=line_item_data["quantity"],
            unit_price=line_item_data["unit_price"],
            total_price=line_item_data["unit_price"] * line_item_data["quantity"],
            modifiers=line_item_data.get("modifiers", []),
            special_instructions=line_item_data.get("special_instructions", "")
        )
        
        order.line_items.append(line_item)
        order.updated_at = datetime.now()
        
        # Recalculate totals
        await self.calculate_totals(order_id)
        
        logger.info(f"Added line item {line_item.id} to order {order_id}")
        return line_item
    
    async def update_line_item(self, order_id: str, line_item_id: str, updates: Dict[str, Any]) -> LineItem:
        """Update existing line item"""
        if order_id not in self.orders:
            raise ValueError(f"Order {order_id} not found")
        
        order = self.orders[order_id]
        line_item = next((li for li in order.line_items if li.id == line_item_id), None)
        
        if not line_item:
            raise ValueError(f"Line item {line_item_id} not found")
        
        # Apply updates
        for key, value in updates.items():
            if hasattr(line_item, key):
                setattr(line_item, key, value)
        
        # Recalculate total price
        line_item.total_price = line_item.unit_price * line_item.quantity
        order.updated_at = datetime.now()
        
        # Recalculate order totals
        await self.calculate_totals(order_id)
        
        return line_item
    
    async def remove_line_item(self, order_id: str, line_item_id: str) -> bool:
        """Remove line item from order"""
        if order_id not in self.orders:
            return False
        
        order = self.orders[order_id]
        order.line_items = [li for li in order.line_items if li.id != line_item_id]
        order.updated_at = datetime.now()
        
        # Recalculate totals
        await self.calculate_totals(order_id)
        
        return True
    
    async def calculate_totals(self, order_id: str) -> OrderTotals:
        """Calculate order totals"""
        if order_id not in self.orders:
            raise ValueError(f"Order {order_id} not found")
        
        order = self.orders[order_id]
        
        subtotal = sum(li.total_price for li in order.line_items)
        tax_rate = self.config.get("tax_rate", 0.0825)  # 8.25% default
        tax = round(subtotal * tax_rate, 2)
        total = subtotal + tax
        
        order.totals = OrderTotals(
            subtotal=subtotal,
            tax=tax,
            total=total
        )
        
        return order.totals
    
    async def send_to_kitchen(self, order_id: str) -> bool:
        """Send order to kitchen (KDS)"""
        if order_id not in self.orders:
            return False
        
        order = self.orders[order_id]
        order.status = OrderStatus.IN_KITCHEN
        order.updated_at = datetime.now()
        
        # Add to kitchen queue
        if order_id not in self.kitchen_orders:
            self.kitchen_orders.append(order_id)
        
        # Set estimated ready time (8-12 minutes for demo)
        import random
        ready_minutes = random.randint(8, 12)
        order.estimated_ready_time = datetime.now().replace(
            minute=(datetime.now().minute + ready_minutes) % 60
        )
        
        logger.info(f"Order {order_id} sent to kitchen, ready in ~{ready_minutes} minutes")
        return True
    
    async def void_order(self, order_id: str, reason: str = "") -> bool:
        """Void an order"""
        if order_id not in self.orders:
            return False
        
        order = self.orders[order_id]
        order.status = OrderStatus.VOIDED
        order.updated_at = datetime.now()
        order.metadata["void_reason"] = reason
        
        # Remove from kitchen if present
        if order_id in self.kitchen_orders:
            self.kitchen_orders.remove(order_id)
        
        logger.info(f"Order {order_id} voided: {reason}")
        return True
    
    async def get_order_status(self, order_id: str) -> Optional[POSOrder]:
        """Get order status"""
        return self.orders.get(order_id)

# ================================
# TOAST POS ADAPTER
# ================================

class ToastPOSAdapter(POSAdapter):
    """Toast POS system adapter"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = config.get("api_key")
        self.restaurant_guid = config.get("restaurant_guid")
        self.base_url = config.get("base_url", "https://ws-api.toasttab.com")
        self.location_guid = config.get("location_guid")
        
    async def connect(self) -> bool:
        """Connect to Toast POS API"""
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Toast-Restaurant-External-ID": self.restaurant_guid
                }
                
                response = await client.get(
                    f"{self.base_url}/restaurants/v1/restaurants/{self.restaurant_guid}",
                    headers=headers
                )
                
                if response.status_code == 200:
                    self.is_connected = True
                    logger.info("Connected to Toast POS system")
                    return True
                else:
                    logger.error(f"Failed to connect to Toast POS: {response.status_code}")
                    return False
                    
        except Exception as e:
            logger.error(f"Toast POS connection error: {e}")
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from Toast POS"""
        self.is_connected = False
        return True
    
    async def create_order(self, order_data: Dict[str, Any]) -> POSOrder:
        """Create order in Toast POS"""
        # Implementation would call Toast API
        # This is a placeholder showing the structure
        toast_order_data = {
            "restaurantGuid": self.restaurant_guid,
            "locationGuid": self.location_guid,
            "orderDate": datetime.now().isoformat(),
            "selections": [],
            "payments": []
        }
        
        # Would make actual API call here
        # For now, return mock order
        order = POSOrder(
            id=f"TOAST-{uuid.uuid4()}",
            external_id="toast_internal_id",
            location_info={"location_guid": self.location_guid}
        )
        
        return order
    
    # Other methods would implement actual Toast API calls
    async def add_line_item(self, order_id: str, line_item: Dict[str, Any]) -> LineItem:
        raise NotImplementedError("Toast API implementation needed")
    
    async def update_line_item(self, order_id: str, line_item_id: str, updates: Dict[str, Any]) -> LineItem:
        raise NotImplementedError("Toast API implementation needed")
    
    async def remove_line_item(self, order_id: str, line_item_id: str) -> bool:
        raise NotImplementedError("Toast API implementation needed")
    
    async def calculate_totals(self, order_id: str) -> OrderTotals:
        raise NotImplementedError("Toast API implementation needed")
    
    async def send_to_kitchen(self, order_id: str) -> bool:
        raise NotImplementedError("Toast API implementation needed")
    
    async def void_order(self, order_id: str, reason: str = "") -> bool:
        raise NotImplementedError("Toast API implementation needed")
    
    async def get_order_status(self, order_id: str) -> Optional[POSOrder]:
        raise NotImplementedError("Toast API implementation needed")

# ================================
# SQUARE POS ADAPTER
# ================================

class SquarePOSAdapter(POSAdapter):
    """Square POS system adapter"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.access_token = config.get("access_token")
        self.application_id = config.get("application_id")
        self.location_id = config.get("location_id")
        self.environment = config.get("environment", "production")  # or "sandbox"
        
        if self.environment == "sandbox":
            self.base_url = "https://connect.squareupsandbox.com"
        else:
            self.base_url = "https://connect.squareup.com"
    
    async def connect(self) -> bool:
        """Connect to Square API"""
        try:
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Bearer {self.access_token}",
                    "Square-Version": "2023-10-18"
                }
                
                response = await client.get(
                    f"{self.base_url}/v2/locations/{self.location_id}",
                    headers=headers
                )
                
                if response.status_code == 200:
                    self.is_connected = True
                    logger.info("Connected to Square POS system")
                    return True
                else:
                    logger.error(f"Failed to connect to Square POS: {response.status_code}")
                    return False
                    
        except Exception as e:
            logger.error(f"Square POS connection error: {e}")
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from Square POS"""
        self.is_connected = False
        return True
    
    async def create_order(self, order_data: Dict[str, Any]) -> POSOrder:
        """Create order in Square POS"""
        # Implementation would use Square Orders API
        # This is a placeholder
        square_order_data = {
            "location_id": self.location_id,
            "line_items": [],
            "order": {
                "location_id": self.location_id,
                "source": {
                    "name": "GhostVoice Drive-Thru"
                }
            }
        }
        
        # Would make actual API call here
        order = POSOrder(
            id=f"SQUARE-{uuid.uuid4()}",
            external_id="square_internal_id",
            location_info={"location_id": self.location_id}
        )
        
        return order
    
    # Other methods would implement actual Square API calls
    async def add_line_item(self, order_id: str, line_item: Dict[str, Any]) -> LineItem:
        raise NotImplementedError("Square API implementation needed")
    
    async def update_line_item(self, order_id: str, line_item_id: str, updates: Dict[str, Any]) -> LineItem:
        raise NotImplementedError("Square API implementation needed")
    
    async def remove_line_item(self, order_id: str, line_item_id: str) -> bool:
        raise NotImplementedError("Square API implementation needed")
    
    async def calculate_totals(self, order_id: str) -> OrderTotals:
        raise NotImplementedError("Square API implementation needed")
    
    async def send_to_kitchen(self, order_id: str) -> bool:
        raise NotImplementedError("Square API implementation needed")
    
    async def void_order(self, order_id: str, reason: str = "") -> bool:
        raise NotImplementedError("Square API implementation needed")
    
    async def get_order_status(self, order_id: str) -> Optional[POSOrder]:
        raise NotImplementedError("Square API implementation needed")

# ================================
# POS ADAPTER FACTORY
# ================================

class POSAdapterFactory:
    """Factory for creating POS adapters"""
    
    ADAPTERS = {
        "mock": MockPOSAdapter,
        "toast": ToastPOSAdapter,
        "square": SquarePOSAdapter,
        # Add more POS systems as needed
    }
    
    @classmethod
    def create_adapter(cls, pos_system: str, config: Dict[str, Any]) -> POSAdapter:
        """Create a POS adapter instance"""
        if pos_system not in cls.ADAPTERS:
            raise ValueError(f"Unsupported POS system: {pos_system}")
        
        adapter_class = cls.ADAPTERS[pos_system]
        return adapter_class(config)
    
    @classmethod
    def get_supported_systems(cls) -> List[str]:
        """Get list of supported POS systems"""
        return list(cls.ADAPTERS.keys())

# ================================
# POS MANAGER
# ================================

class POSManager:
    """High-level manager for POS operations"""
    
    def __init__(self, pos_system: str, config: Dict[str, Any]):
        self.adapter = POSAdapterFactory.create_adapter(pos_system, config)
        
    async def initialize(self) -> bool:
        """Initialize the POS connection"""
        return await self.adapter.connect()
    
    async def cleanup(self) -> bool:
        """Cleanup POS connection"""
        return await self.adapter.disconnect()
    
    async def create_drive_thru_order(self, cart_data: Dict[str, Any], 
                                    customer_info: Dict[str, Any] = None,
                                    lane_id: str = "lane_1") -> POSOrder:
        """Create a drive-thru order from cart data"""
        
        order_data = {
            "location_info": {
                "type": "drive_thru",
                "lane_id": lane_id,
                "channel": "voice_ai"
            },
            "customer_info": customer_info or {},
            "metadata": {
                "source": "ghostvoice_ai",
                "channel": "drive_thru",
                "lane": lane_id,
                "created_by": "voice_ai_system"
            }
        }
        
        # Create the order
        order = await self.adapter.create_order(order_data)
        
        # Add line items from cart
        for line in cart_data.get("lines", []):
            line_item_data = {
                "sku": line["sku"],
                "name": line.get("name", line["sku"]),
                "quantity": line.get("qty", 1),
                "unit_price": line.get("unit_price", 0.0),
                "modifiers": line.get("mods", []),
                "special_instructions": line.get("special_instructions", "")
            }
            
            await self.adapter.add_line_item(order.id, line_item_data)
        
        return order
    
    async def finalize_order(self, order_id: str) -> bool:
        """Finalize order and send to kitchen"""
        # Calculate final totals
        await self.adapter.calculate_totals(order_id)
        
        # Send to kitchen
        return await self.adapter.send_to_kitchen(order_id)
    
    async def modify_order(self, order_id: str, modifications: List[Dict[str, Any]]) -> bool:
        """Apply modifications to an order"""
        try:
            for mod in modifications:
                action = mod.get("action")
                
                if action == "add_item":
                    await self.adapter.add_line_item(order_id, mod["item_data"])
                elif action == "remove_item":
                    await self.adapter.remove_line_item(order_id, mod["line_item_id"])
                elif action == "update_item":
                    await self.adapter.update_line_item(order_id, mod["line_item_id"], mod["updates"])
                elif action == "void_order":
                    await self.adapter.void_order(order_id, mod.get("reason", "Customer request"))
            
            return True
        except Exception as e:
            logger.error(f"Error modifying order {order_id}: {e}")
            return False

# ================================
# TESTING
# ================================

async def test_pos_integration():
    """Test POS integration"""
    print("=== POS Integration Test ===")
    
    # Create mock POS manager
    config = {"tax_rate": 0.0825}
    pos_manager = POSManager("mock", config)
    
    # Initialize
    await pos_manager.initialize()
    
    # Create sample cart
    cart_data = {
        "lines": [
            {
                "sku": "BGR_CL",
                "name": "Classic Burger",
                "qty": 1,
                "unit_price": 4.49,
                "mods": [{"group_id": "CHEESE", "option_ids": ["AMER"]}]
            },
            {
                "sku": "FRIES_SM",
                "name": "Small Fries",
                "qty": 1,
                "unit_price": 2.29
            }
        ]
    }
    
    # Create order
    order = await pos_manager.create_drive_thru_order(cart_data, lane_id="lane_1")
    print(f"Created order: {order.id}")
    print(f"Total: ${order.totals.total}")
    
    # Finalize order
    success = await pos_manager.finalize_order(order.id)
    print(f"Order finalized: {success}")
    
    # Check status
    status = await pos_manager.adapter.get_order_status(order.id)
    print(f"Order status: {status.status.value}")
    
    await pos_manager.cleanup()

if __name__ == "__main__":
    asyncio.run(test_pos_integration())