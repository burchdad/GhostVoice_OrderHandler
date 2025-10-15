"""
GhostMenu API - Restaurant Menu and Pricing Engine
FastAPI microservice for drive-thru order management
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
import json
import logging
from datetime import datetime
import uuid

app = FastAPI(
    title="GhostMenu API", 
    version="1.0.0",
    description="Restaurant menu, pricing, and order management API for drive-thru systems"
)

# CORS middleware for web frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = logging.getLogger(__name__)

# ================================
# DATA MODELS
# ================================

class ModOption(BaseModel):
    id: str
    name: str
    delta: float = 0.0
    allergens: List[str] = []

class ModGroup(BaseModel):
    id: str
    name: str
    required: bool = False
    multi: bool = False
    max_selections: Optional[int] = None
    options: List[ModOption]

class ComboOption(BaseModel):
    id: str
    name: str
    delta: float
    link_skus: List[str] = []

class MenuItem(BaseModel):
    sku: str
    name: str
    aliases: List[str] = []
    category: str = "main"
    base_price: float
    tax_category: str = "prepared_food"
    mod_groups: List[ModGroup] = []
    combos: List[ComboOption] = []
    constraints: List[str] = []
    allergens: List[str] = []
    available: bool = True
    nutrition_info: Optional[Dict[str, Any]] = None

class UpsellRule(BaseModel):
    id: str
    trigger_contains: List[str]
    trigger_skus: List[str] = []
    suggest: List[str]
    copy: str
    conditions: Dict[str, Any] = {}

class Modifier(BaseModel):
    group_id: str
    option_ids: List[str]

class CartLine(BaseModel):
    sku: str
    qty: int = Field(default=1, ge=1)
    mods: List[Modifier] = []
    special_instructions: str = ""

class Cart(BaseModel):
    lines: List[CartLine] = []
    customer_id: Optional[str] = None
    discount_codes: List[str] = []

class PriceBreakdown(BaseModel):
    subtotal: float
    tax: float
    discounts: float = 0.0
    total: float
    line_details: List[Dict[str, Any]] = []

class OrderValidation(BaseModel):
    valid: bool
    violations: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []

class UpsellSuggestion(BaseModel):
    copy: Optional[str] = None
    suggestions: List[Dict[str, Any]] = []
    timing: str = "after_item"

# ================================
# DEMO RESTAURANT DATA
# ================================

DEMO_MENU = {
    "restaurant_info": {
        "name": "GhostBurger Express",
        "tax_rate": 0.0825,  # 8.25%
        "currency": "USD",
        "timezone": "America/New_York"
    },
    "items": [
        {
            "sku": "BGR_CL",
            "name": "Classic Burger",
            "aliases": ["classic", "burger", "cheeseburger", "hamburger"],
            "category": "burgers",
            "base_price": 4.49,
            "tax_category": "prepared_food",
            "allergens": ["gluten", "sesame"],
            "mod_groups": [
                {
                    "id": "COOK_TEMP",
                    "name": "Cook Temperature",
                    "required": False,
                    "multi": False,
                    "options": [
                        {"id": "RARE", "name": "Rare", "delta": 0.0},
                        {"id": "MED_RARE", "name": "Medium Rare", "delta": 0.0},
                        {"id": "MEDIUM", "name": "Medium", "delta": 0.0},
                        {"id": "MED_WELL", "name": "Medium Well", "delta": 0.0},
                        {"id": "WELL", "name": "Well Done", "delta": 0.0}
                    ]
                },
                {
                    "id": "CHEESE",
                    "name": "Cheese",
                    "required": False,
                    "multi": False,
                    "options": [
                        {"id": "NONE", "name": "No Cheese", "delta": 0.0},
                        {"id": "AMER", "name": "American", "delta": 0.50, "allergens": ["dairy"]},
                        {"id": "SWISS", "name": "Swiss", "delta": 0.60, "allergens": ["dairy"]},
                        {"id": "CHED", "name": "Cheddar", "delta": 0.60, "allergens": ["dairy"]},
                        {"id": "PEPPER", "name": "Pepper Jack", "delta": 0.70, "allergens": ["dairy"]}
                    ]
                },
                {
                    "id": "TOPPINGS",
                    "name": "Toppings",
                    "required": False,
                    "multi": True,
                    "max_selections": 5,
                    "options": [
                        {"id": "LETT", "name": "Lettuce", "delta": 0.0},
                        {"id": "TOMA", "name": "Tomato", "delta": 0.0},
                        {"id": "ONIO", "name": "Onion", "delta": 0.0},
                        {"id": "PICK", "name": "Pickles", "delta": 0.0},
                        {"id": "MAYO", "name": "Mayo", "delta": 0.0, "allergens": ["eggs"]},
                        {"id": "KETCH", "name": "Ketchup", "delta": 0.0},
                        {"id": "MUST", "name": "Mustard", "delta": 0.0},
                        {"id": "BACON", "name": "Bacon", "delta": 1.50},
                        {"id": "AVOC", "name": "Avocado", "delta": 1.00}
                    ]
                },
                {
                    "id": "BUN_TYPE",
                    "name": "Bun",
                    "required": True,
                    "multi": False,
                    "options": [
                        {"id": "REG", "name": "Regular Bun", "delta": 0.0, "allergens": ["gluten", "sesame"]},
                        {"id": "GF", "name": "Gluten-Free Bun", "delta": 1.00},
                        {"id": "PRET", "name": "Pretzel Bun", "delta": 0.75, "allergens": ["gluten"]}
                    ]
                }
            ],
            "combos": [
                {"id": "COMBO1", "name": "Make it a Combo (Fries + Drink)", "delta": 2.50, "link_skus": ["FRIES_SM", "DRK_MD"]}
            ]
        },
        {
            "sku": "BGR_DBL",
            "name": "Double Cheeseburger",
            "aliases": ["double", "double burger", "double cheese"],
            "category": "burgers",
            "base_price": 6.99,
            "tax_category": "prepared_food",
            "allergens": ["gluten", "sesame", "dairy"],
            "mod_groups": [
                # Inherits same mod groups as classic burger
            ]
        },
        {
            "sku": "CHKN_SAND",
            "name": "Crispy Chicken Sandwich",
            "aliases": ["chicken", "chicken sandwich", "crispy chicken"],
            "category": "chicken",
            "base_price": 5.49,
            "tax_category": "prepared_food",
            "allergens": ["gluten"],
            "mod_groups": [
                {
                    "id": "SAUCE",
                    "name": "Sauce",
                    "required": False,
                    "multi": True,
                    "options": [
                        {"id": "MAYO", "name": "Mayo", "delta": 0.0, "allergens": ["eggs"]},
                        {"id": "RANCH", "name": "Ranch", "delta": 0.25, "allergens": ["dairy"]},
                        {"id": "BBQ", "name": "BBQ", "delta": 0.25},
                        {"id": "BUFFALO", "name": "Buffalo", "delta": 0.25},
                        {"id": "HONEY_MUST", "name": "Honey Mustard", "delta": 0.25}
                    ]
                }
            ],
            "combos": [
                {"id": "COMBO1", "name": "Make it a Combo (Fries + Drink)", "delta": 2.50, "link_skus": ["FRIES_SM", "DRK_MD"]}
            ]
        },
        {
            "sku": "FRIES_SM",
            "name": "Small Fries",
            "aliases": ["fries", "small fries", "french fries"],
            "category": "sides",
            "base_price": 2.29,
            "tax_category": "prepared_food",
            "mod_groups": [
                {
                    "id": "SEASONING",
                    "name": "Seasoning",
                    "required": False,
                    "multi": False,
                    "options": [
                        {"id": "NONE", "name": "No Seasoning", "delta": 0.0},
                        {"id": "SALT", "name": "Salt", "delta": 0.0},
                        {"id": "CAJUN", "name": "Cajun", "delta": 0.25},
                        {"id": "GARLIC", "name": "Garlic Parmesan", "delta": 0.50, "allergens": ["dairy"]}
                    ]
                }
            ]
        },
        {
            "sku": "FRIES_MD",
            "name": "Medium Fries",
            "aliases": ["medium fries"],
            "category": "sides",
            "base_price": 2.89,
            "tax_category": "prepared_food"
        },
        {
            "sku": "FRIES_LG",
            "name": "Large Fries",
            "aliases": ["large fries", "big fries"],
            "category": "sides",
            "base_price": 3.49,
            "tax_category": "prepared_food"
        },
        {
            "sku": "DRK_SM",
            "name": "Small Drink",
            "aliases": ["small drink", "small soda"],
            "category": "drinks",
            "base_price": 1.49,
            "tax_category": "prepared_food",
            "mod_groups": [
                {
                    "id": "FLAVOR",
                    "name": "Flavor",
                    "required": True,
                    "multi": False,
                    "options": [
                        {"id": "COKE", "name": "Coca-Cola", "delta": 0.0},
                        {"id": "DIET", "name": "Diet Coke", "delta": 0.0},
                        {"id": "SPR", "name": "Sprite", "delta": 0.0},
                        {"id": "DP", "name": "Dr Pepper", "delta": 0.0},
                        {"id": "ORANGE", "name": "Orange Fanta", "delta": 0.0},
                        {"id": "LEMON", "name": "Lemonade", "delta": 0.0},
                        {"id": "TEA", "name": "Sweet Tea", "delta": 0.0},
                        {"id": "WATER", "name": "Water", "delta": -0.50}
                    ]
                }
            ]
        },
        {
            "sku": "DRK_MD",
            "name": "Medium Drink",
            "aliases": ["medium drink", "medium soda"],
            "category": "drinks",
            "base_price": 1.99,
            "tax_category": "prepared_food",
            "mod_groups": [
                {
                    "id": "FLAVOR",
                    "name": "Flavor",
                    "required": True,
                    "multi": False,
                    "options": [
                        {"id": "COKE", "name": "Coca-Cola", "delta": 0.0},
                        {"id": "DIET", "name": "Diet Coke", "delta": 0.0},
                        {"id": "SPR", "name": "Sprite", "delta": 0.0},
                        {"id": "DP", "name": "Dr Pepper", "delta": 0.0},
                        {"id": "ORANGE", "name": "Orange Fanta", "delta": 0.0},
                        {"id": "LEMON", "name": "Lemonade", "delta": 0.0},
                        {"id": "TEA", "name": "Sweet Tea", "delta": 0.0},
                        {"id": "WATER", "name": "Water", "delta": -0.50}
                    ]
                }
            ]
        },
        {
            "sku": "NUGGETS_6",
            "name": "6-Piece Chicken Nuggets",
            "aliases": ["nuggets", "chicken nuggets", "6 nuggets"],
            "category": "chicken",
            "base_price": 4.99,
            "tax_category": "prepared_food",
            "mod_groups": [
                {
                    "id": "SAUCE",
                    "name": "Dipping Sauce",
                    "required": False,
                    "multi": True,
                    "max_selections": 3,
                    "options": [
                        {"id": "BBQ", "name": "BBQ", "delta": 0.0},
                        {"id": "RANCH", "name": "Ranch", "delta": 0.0, "allergens": ["dairy"]},
                        {"id": "HONEY_MUST", "name": "Honey Mustard", "delta": 0.0},
                        {"id": "BUFFALO", "name": "Buffalo", "delta": 0.0},
                        {"id": "SWEET_SOUR", "name": "Sweet & Sour", "delta": 0.0}
                    ]
                }
            ],
            "combos": [
                {"id": "COMBO1", "name": "Make it a Combo (Fries + Drink)", "delta": 2.50, "link_skus": ["FRIES_SM", "DRK_MD"]}
            ]
        }
    ],
    "upsell_rules": [
        {
            "id": "combo_upsell",
            "trigger_contains": ["burger", "chicken", "nuggets"],
            "suggest": ["COMBO1"],
            "copy": "Want to make it a combo with fries and a drink for just $2.50 more?",
            "conditions": {"not_already_combo": True}
        },
        {
            "id": "size_upsell",
            "trigger_skus": ["FRIES_SM", "DRK_SM"],
            "suggest": ["FRIES_MD", "DRK_MD"],
            "copy": "Upgrade to medium for just 60 cents more?",
            "conditions": {"timing": "after_item"}
        },
        {
            "id": "dessert_upsell",
            "trigger_contains": ["combo"],
            "suggest": ["COOKIE", "SHAKE"],
            "copy": "How about a fresh-baked cookie or milkshake to complete your meal?",
            "conditions": {"cart_total_min": 8.0}
        }
    ]
}

# ================================
# HELPER FUNCTIONS
# ================================

def find_item_by_sku(sku: str) -> Optional[Dict]:
    """Find menu item by SKU"""
    return next((item for item in DEMO_MENU["items"] if item["sku"] == sku), None)

def search_items_by_query(query: str) -> List[Dict]:
    """Search menu items by name or aliases"""
    query_lower = query.lower().strip()
    matches = []
    
    for item in DEMO_MENU["items"]:
        if not item.get("available", True):
            continue
            
        # Check name
        if query_lower in item["name"].lower():
            matches.append({
                "sku": item["sku"],
                "name": item["name"],
                "base_price": item["base_price"],
                "category": item["category"],
                "match_score": 1.0
            })
            continue
            
        # Check aliases
        for alias in item.get("aliases", []):
            if query_lower in alias.lower() or alias.lower() in query_lower:
                matches.append({
                    "sku": item["sku"],
                    "name": item["name"],
                    "base_price": item["base_price"],
                    "category": item["category"],
                    "match_score": 0.8
                })
                break
    
    # Sort by match score, then by price
    matches.sort(key=lambda x: (-x["match_score"], x["base_price"]))
    return matches

def calculate_line_price(line: CartLine) -> float:
    """Calculate price for a single cart line including modifiers"""
    item = find_item_by_sku(line.sku)
    if not item:
        return 0.0
        
    price = item["base_price"]
    
    # Add modifier costs
    for mod in line.mods:
        mod_group = next((g for g in item.get("mod_groups", []) if g["id"] == mod.group_id), None)
        if not mod_group:
            continue
            
        for option_id in mod.option_ids:
            option = next((o for o in mod_group["options"] if o["id"] == option_id), None)
            if option:
                price += option["delta"]
    
    return round(price * line.qty, 2)

def validate_cart_line(line: CartLine) -> List[str]:
    """Validate a single cart line for errors"""
    violations = []
    item = find_item_by_sku(line.sku)
    
    if not item:
        violations.append(f"Unknown item: {line.sku}")
        return violations
        
    if not item.get("available", True):
        violations.append(f"Item unavailable: {item['name']}")
    
    # Check required mod groups
    for mod_group in item.get("mod_groups", []):
        if mod_group.get("required", False):
            user_mod = next((m for m in line.mods if m.group_id == mod_group["id"]), None)
            if not user_mod or len(user_mod.option_ids) == 0:
                violations.append(f"Required selection missing: {mod_group['name']}")
        
        # Check max selections
        if mod_group.get("max_selections"):
            user_mod = next((m for m in line.mods if m.group_id == mod_group["id"]), None)
            if user_mod and len(user_mod.option_ids) > mod_group["max_selections"]:
                violations.append(f"Too many {mod_group['name']} selections (max {mod_group['max_selections']})")
    
    return violations

# ================================
# API ENDPOINTS
# ================================

@app.get("/")
async def root():
    """API status endpoint"""
    return {
        "service": "GhostMenu API",
        "version": "1.0.0",
        "status": "operational",
        "restaurant": DEMO_MENU["restaurant_info"]["name"],
        "items_available": len([i for i in DEMO_MENU["items"] if i.get("available", True)]),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "menu_loaded": len(DEMO_MENU["items"]) > 0
    }

@app.get("/menu")
async def get_full_menu():
    """Get complete menu with all items and pricing"""
    return {
        "restaurant": DEMO_MENU["restaurant_info"],
        "categories": list(set(item["category"] for item in DEMO_MENU["items"])),
        "items": DEMO_MENU["items"],
        "last_updated": datetime.now().isoformat()
    }

@app.get("/menu/categories")
async def get_categories():
    """Get all menu categories"""
    categories = {}
    for item in DEMO_MENU["items"]:
        cat = item["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append({
            "sku": item["sku"],
            "name": item["name"],
            "base_price": item["base_price"]
        })
    return categories

@app.get("/items")
async def search_items(query: str):
    """Search menu items by name or alias"""
    if not query or len(query.strip()) < 2:
        raise HTTPException(status_code=400, detail="Query must be at least 2 characters")
    
    results = search_items_by_query(query)
    return {
        "query": query,
        "results": results,
        "count": len(results)
    }

@app.get("/items/{sku}")
async def get_item_details(sku: str):
    """Get detailed information about a specific menu item"""
    item = find_item_by_sku(sku)
    if not item:
        raise HTTPException(status_code=404, detail=f"Item not found: {sku}")
    
    return item

@app.post("/pricing/quote")
async def get_pricing_quote(cart: Cart):
    """Calculate pricing for a cart with tax and totals"""
    subtotal = 0.0
    line_details = []
    
    for line in cart.lines:
        line_price = calculate_line_price(line)
        subtotal += line_price
        
        item = find_item_by_sku(line.sku)
        line_details.append({
            "sku": line.sku,
            "name": item["name"] if item else "Unknown",
            "qty": line.qty,
            "unit_price": round(line_price / line.qty, 2) if line.qty > 0 else 0.0,
            "total_price": line_price,
            "modifiers": [
                {
                    "group": mod.group_id,
                    "options": mod.option_ids
                } for mod in line.mods
            ]
        })
    
    tax_rate = DEMO_MENU["restaurant_info"]["tax_rate"]
    tax = round(subtotal * tax_rate, 2)
    total = round(subtotal + tax, 2)
    
    return PriceBreakdown(
        subtotal=subtotal,
        tax=tax,
        total=total,
        line_details=line_details
    )

@app.post("/cart/validate")
async def validate_cart(cart: Cart):
    """Validate cart for completeness and constraints"""
    violations = []
    warnings = []
    
    if len(cart.lines) == 0:
        violations.append({"type": "empty_cart", "message": "Cart is empty"})
        return OrderValidation(valid=False, violations=violations)
    
    for i, line in enumerate(cart.lines):
        line_violations = validate_cart_line(line)
        for violation in line_violations:
            violations.append({
                "type": "line_validation",
                "line_index": i,
                "sku": line.sku,
                "message": violation
            })
    
    return OrderValidation(
        valid=len(violations) == 0,
        violations=violations,
        warnings=warnings
    )

@app.get("/upsell")
async def get_upsell_suggestions(cart_skus: str = ""):
    """Get upsell suggestions based on current cart"""
    skus = [s.strip() for s in cart_skus.split(",") if s.strip()] if cart_skus else []
    
    suggestions = []
    
    for rule in DEMO_MENU["upsell_rules"]:
        # Check trigger conditions
        triggered = False
        
        # Check trigger_contains
        if rule.get("trigger_contains"):
            for sku in skus:
                item = find_item_by_sku(sku)
                if item:
                    item_text = f"{item['name']} {' '.join(item.get('aliases', []))}"
                    if any(trigger in item_text.lower() for trigger in rule["trigger_contains"]):
                        triggered = True
                        break
        
        # Check trigger_skus
        if rule.get("trigger_skus") and any(sku in rule["trigger_skus"] for sku in skus):
            triggered = True
        
        if triggered:
            suggestion_items = []
            for suggest_sku in rule["suggest"]:
                if suggest_sku == "COMBO1":
                    # Handle combo special case
                    suggestion_items.append({
                        "type": "combo",
                        "name": "Combo Upgrade",
                        "description": "Fries + Drink",
                        "price_delta": 2.50
                    })
                else:
                    item = find_item_by_sku(suggest_sku)
                    if item:
                        suggestion_items.append({
                            "sku": suggest_sku,
                            "name": item["name"],
                            "price": item["base_price"]
                        })
            
            if suggestion_items:
                suggestions.append({
                    "rule_id": rule["id"],
                    "copy": rule["copy"],
                    "suggestions": suggestion_items
                })
                break  # Only return first matching upsell
    
    return UpsellSuggestion(
        copy=suggestions[0]["copy"] if suggestions else None,
        suggestions=suggestions[0]["suggestions"] if suggestions else [],
        timing="immediate"
    )

@app.post("/orders/create")
async def create_order(cart: Cart):
    """Create a new order from cart (placeholder for POS integration)"""
    # Validate cart first
    validation = await validate_cart(cart)
    if not validation.valid:
        raise HTTPException(status_code=400, detail={"message": "Cart validation failed", "violations": validation.violations})
    
    # Calculate pricing
    pricing = await get_pricing_quote(cart)
    
    # Generate order ID
    order_id = f"ORD-{int(time.time())}-{str(uuid.uuid4())[:8].upper()}"
    
    order = {
        "order_id": order_id,
        "timestamp": datetime.now().isoformat(),
        "cart": cart.dict(),
        "pricing": pricing.dict(),
        "status": "draft",
        "location": "drive_thru_lane_1"
    }
    
    return {
        "order_id": order_id,
        "status": "created",
        "total": pricing.total,
        "estimated_time": "8-12 minutes",
        "order": order
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)