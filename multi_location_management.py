"""
Multi-Location Management System for GhostVoice
Centralized management for restaurant chains and multi-location operations
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import uuid

logger = logging.getLogger(__name__)

# ================================
# MULTI-LOCATION DATA MODELS
# ================================

class LocationStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"
    PENDING_SETUP = "pending_setup"
    SUSPENDED = "suspended"

class LocationType(Enum):
    FLAGSHIP = "flagship"
    STANDARD = "standard"
    EXPRESS = "express"
    FOOD_TRUCK = "food_truck"
    GHOST_KITCHEN = "ghost_kitchen"
    KIOSK = "kiosk"

class RegionTier(Enum):
    TIER_1 = "tier_1"  # Major metropolitan areas
    TIER_2 = "tier_2"  # Mid-size cities
    TIER_3 = "tier_3"  # Small cities/towns
    RURAL = "rural"    # Rural areas

@dataclass
class LocationAddress:
    """Physical address information"""
    street: str
    city: str
    state: str
    zip_code: str
    country: str = "USA"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: str = "America/New_York"

@dataclass
class LocationOperatingHours:
    """Operating hours for a location"""
    monday: Dict[str, str] = field(default_factory=lambda: {"open": "06:00", "close": "22:00"})
    tuesday: Dict[str, str] = field(default_factory=lambda: {"open": "06:00", "close": "22:00"})
    wednesday: Dict[str, str] = field(default_factory=lambda: {"open": "06:00", "close": "22:00"})
    thursday: Dict[str, str] = field(default_factory=lambda: {"open": "06:00", "close": "22:00"})
    friday: Dict[str, str] = field(default_factory=lambda: {"open": "06:00", "close": "23:00"})
    saturday: Dict[str, str] = field(default_factory=lambda: {"open": "07:00", "close": "23:00"})
    sunday: Dict[str, str] = field(default_factory=lambda: {"open": "07:00", "close": "21:00"})
    holidays: Dict[str, Dict[str, str]] = field(default_factory=dict)

@dataclass
class RestaurantLocation:
    """Individual restaurant location"""
    location_id: str
    name: str
    address: LocationAddress
    location_type: LocationType
    status: LocationStatus = LocationStatus.PENDING_SETUP
    
    # Operational Details
    operating_hours: LocationOperatingHours = field(default_factory=LocationOperatingHours)
    phone_number: Optional[str] = None
    email: Optional[str] = None
    manager_name: Optional[str] = None
    
    # Business Details
    seating_capacity: int = 0
    drive_thru_enabled: bool = False
    delivery_enabled: bool = True
    pickup_enabled: bool = True
    
    # System Configuration
    voice_system_config: Dict[str, Any] = field(default_factory=dict)
    pos_integration: Dict[str, Any] = field(default_factory=dict)
    payment_processors: List[str] = field(default_factory=list)
    
    # Hierarchy and Grouping
    region_id: Optional[str] = None
    district_id: Optional[str] = None
    franchise_id: Optional[str] = None
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    setup_completed: bool = False
    
    # Performance Metrics
    monthly_revenue: float = 0.0
    avg_order_value: float = 0.0
    daily_orders: int = 0
    customer_rating: float = 0.0

@dataclass
class LocationGroup:
    """Group of locations (region, district, etc.)"""
    group_id: str
    name: str
    group_type: str  # "region", "district", "franchise", "custom"
    parent_group_id: Optional[str] = None
    location_ids: List[str] = field(default_factory=list)
    manager_id: Optional[str] = None
    settings: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

@dataclass
class SystemConfiguration:
    """System-wide configuration that can be inherited by locations"""
    config_id: str
    name: str
    config_type: str  # "voice", "pos", "payment", "menu", "operations"
    settings: Dict[str, Any]
    applies_to: List[str] = field(default_factory=list)  # location_ids or group_ids
    priority: int = 0  # Higher priority overrides lower
    active: bool = True
    created_by: str = "system"
    created_at: datetime = field(default_factory=datetime.now)

# ================================
# LOCATION HIERARCHY MANAGER
# ================================

class LocationHierarchyManager:
    """Manage hierarchical structure of locations"""
    
    def __init__(self):
        self.locations: Dict[str, RestaurantLocation] = {}
        self.groups: Dict[str, LocationGroup] = {}
        self.hierarchy_cache: Dict[str, List[str]] = {}
        
    def add_location(self, location: RestaurantLocation) -> bool:
        """Add new location to the system"""
        try:
            self.locations[location.location_id] = location
            
            # Add to groups if specified
            if location.region_id:
                self._add_location_to_group(location.location_id, location.region_id)
            if location.district_id:
                self._add_location_to_group(location.location_id, location.district_id)
            if location.franchise_id:
                self._add_location_to_group(location.location_id, location.franchise_id)
            
            # Clear hierarchy cache
            self.hierarchy_cache.clear()
            
            logger.info(f"Added location: {location.name} ({location.location_id})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add location {location.location_id}: {e}")
            return False
    
    def create_location_group(self, group: LocationGroup) -> bool:
        """Create new location group"""
        try:
            self.groups[group.group_id] = group
            logger.info(f"Created group: {group.name} ({group.group_id})")
            return True
        except Exception as e:
            logger.error(f"Failed to create group {group.group_id}: {e}")
            return False
    
    def _add_location_to_group(self, location_id: str, group_id: str):
        """Add location to a group"""
        if group_id in self.groups:
            if location_id not in self.groups[group_id].location_ids:
                self.groups[group_id].location_ids.append(location_id)
    
    def get_location_hierarchy(self, location_id: str) -> Dict[str, Any]:
        """Get full hierarchy for a location"""
        if location_id not in self.locations:
            return {}
        
        location = self.locations[location_id]
        hierarchy = {
            "location": location,
            "groups": {}
        }
        
        # Get all groups this location belongs to
        for group_id, group in self.groups.items():
            if location_id in group.location_ids:
                hierarchy["groups"][group.group_type] = group
        
        return hierarchy
    
    def get_locations_in_group(self, group_id: str, recursive: bool = False) -> List[RestaurantLocation]:
        """Get all locations in a group"""
        if group_id not in self.groups:
            return []
        
        locations = []
        group = self.groups[group_id]
        
        # Direct locations
        for location_id in group.location_ids:
            if location_id in self.locations:
                locations.append(self.locations[location_id])
        
        # Recursive: include child groups
        if recursive:
            child_groups = [g for g in self.groups.values() if g.parent_group_id == group_id]
            for child_group in child_groups:
                locations.extend(self.get_locations_in_group(child_group.group_id, recursive=True))
        
        return locations
    
    def get_location_stats(self, group_id: Optional[str] = None) -> Dict[str, Any]:
        """Get statistics for locations"""
        
        if group_id:
            locations = self.get_locations_in_group(group_id, recursive=True)
        else:
            locations = list(self.locations.values())
        
        if not locations:
            return {"total_locations": 0}
        
        # Calculate statistics
        total_locations = len(locations)
        active_locations = len([l for l in locations if l.status == LocationStatus.ACTIVE])
        total_revenue = sum(l.monthly_revenue for l in locations)
        avg_order_value = sum(l.avg_order_value for l in locations) / total_locations
        total_daily_orders = sum(l.daily_orders for l in locations)
        avg_rating = sum(l.customer_rating for l in locations if l.customer_rating > 0) / max(1, len([l for l in locations if l.customer_rating > 0]))
        
        # Location type breakdown
        type_breakdown = {}
        for location in locations:
            location_type = location.location_type.value
            type_breakdown[location_type] = type_breakdown.get(location_type, 0) + 1
        
        # Status breakdown
        status_breakdown = {}
        for location in locations:
            status = location.status.value
            status_breakdown[status] = status_breakdown.get(status, 0) + 1
        
        return {
            "total_locations": total_locations,
            "active_locations": active_locations,
            "total_monthly_revenue": total_revenue,
            "avg_order_value": avg_order_value,
            "total_daily_orders": total_daily_orders,
            "avg_customer_rating": avg_rating,
            "location_type_breakdown": type_breakdown,
            "status_breakdown": status_breakdown,
            "utilization_rate": active_locations / total_locations if total_locations > 0 else 0
        }

# ================================
# CONFIGURATION MANAGER
# ================================

class ConfigurationManager:
    """Manage system-wide and location-specific configurations"""
    
    def __init__(self):
        self.configurations: Dict[str, SystemConfiguration] = {}
        self.location_configs: Dict[str, Dict[str, Any]] = {}  # location_id -> merged config
        
    def add_configuration(self, config: SystemConfiguration) -> bool:
        """Add new system configuration"""
        try:
            self.configurations[config.config_id] = config
            logger.info(f"Added configuration: {config.name} ({config.config_id})")
            
            # Rebuild affected location configurations
            self._rebuild_location_configs(config.applies_to)
            return True
            
        except Exception as e:
            logger.error(f"Failed to add configuration {config.config_id}: {e}")
            return False
    
    def get_location_config(self, location_id: str, hierarchy_manager: LocationHierarchyManager) -> Dict[str, Any]:
        """Get merged configuration for a specific location"""
        
        if location_id in self.location_configs:
            return self.location_configs[location_id]
        
        # Build configuration from hierarchy
        merged_config = {}
        
        # Get location hierarchy
        hierarchy = hierarchy_manager.get_location_hierarchy(location_id)
        
        # Start with global configurations
        global_configs = [c for c in self.configurations.values() if not c.applies_to or "global" in c.applies_to]
        
        # Add group-specific configurations
        group_configs = []
        for group_type, group in hierarchy.get("groups", {}).items():
            group_configs.extend([
                c for c in self.configurations.values() 
                if group.group_id in c.applies_to
            ])
        
        # Add location-specific configurations
        location_configs = [
            c for c in self.configurations.values() 
            if location_id in c.applies_to
        ]
        
        # Merge configurations by priority (lower priority first)
        all_configs = global_configs + group_configs + location_configs
        all_configs.sort(key=lambda x: x.priority)
        
        for config in all_configs:
            if config.active:
                merged_config = self._merge_config_settings(merged_config, config.settings)
        
        # Cache the result
        self.location_configs[location_id] = merged_config
        
        return merged_config
    
    def _merge_config_settings(self, base_config: Dict[str, Any], new_config: Dict[str, Any]) -> Dict[str, Any]:
        """Merge configuration settings with precedence"""
        
        merged = base_config.copy()
        
        for key, value in new_config.items():
            if isinstance(value, dict) and key in merged and isinstance(merged[key], dict):
                # Recursively merge dictionaries
                merged[key] = self._merge_config_settings(merged[key], value)
            else:
                # Override with new value
                merged[key] = value
        
        return merged
    
    def _rebuild_location_configs(self, affected_targets: List[str]):
        """Rebuild location configurations for affected targets"""
        
        # Clear cache for affected locations
        for target in affected_targets:
            if target in self.location_configs:
                del self.location_configs[target]
            
            # If target is a group, clear all locations in that group
            # (This would require access to hierarchy_manager - simplified for now)
        
        logger.info(f"Cleared configuration cache for targets: {affected_targets}")
    
    def create_voice_system_config(self, name: str, applies_to: List[str]) -> SystemConfiguration:
        """Create voice system configuration template"""
        
        config_id = f"voice_config_{int(time.time())}"
        
        voice_settings = {
            "voice_provider": "elevenlabs",
            "default_voice": "adam",
            "speech_rate": 1.0,
            "voice_stability": 0.75,
            "voice_similarity_boost": 0.75,
            "timeout_settings": {
                "user_response_timeout": 10,
                "order_completion_timeout": 300,
                "silence_timeout": 5
            },
            "language_settings": {
                "primary_language": "en-US",
                "supported_languages": ["en-US", "es-ES"],
                "auto_detect_language": True
            },
            "order_processing": {
                "confirmation_required": True,
                "repeat_order_back": True,
                "price_announcement": True,
                "upsell_enabled": True
            },
            "integration": {
                "pos_system": "square",
                "payment_processor": "stripe",
                "menu_sync_enabled": True
            }
        }
        
        return SystemConfiguration(
            config_id=config_id,
            name=name,
            config_type="voice",
            settings=voice_settings,
            applies_to=applies_to,
            priority=50
        )
    
    def create_operational_config(self, name: str, applies_to: List[str]) -> SystemConfiguration:
        """Create operational configuration template"""
        
        config_id = f"ops_config_{int(time.time())}"
        
        operational_settings = {
            "order_management": {
                "max_concurrent_orders": 20,
                "order_timeout_minutes": 30,
                "auto_accept_orders": False,
                "require_phone_verification": True
            },
            "staff_settings": {
                "min_staff_required": 2,
                "max_orders_per_staff": 10,
                "break_schedule_enabled": True,
                "performance_tracking": True
            },
            "customer_service": {
                "escalation_enabled": True,
                "feedback_collection": True,
                "loyalty_program_enabled": True,
                "complaint_auto_routing": True
            },
            "reporting": {
                "daily_reports_enabled": True,
                "real_time_dashboard": True,
                "export_formats": ["pdf", "excel", "csv"],
                "automated_alerts": True
            }
        }
        
        return SystemConfiguration(
            config_id=config_id,
            name=name,
            config_type="operations",
            settings=operational_settings,
            applies_to=applies_to,
            priority=30
        )

# ================================
# MULTI-LOCATION DASHBOARD
# ================================

class MultiLocationDashboard:
    """Dashboard for managing multiple locations"""
    
    def __init__(self, hierarchy_manager: LocationHierarchyManager, config_manager: ConfigurationManager):
        self.hierarchy_manager = hierarchy_manager
        self.config_manager = config_manager
        
    def get_overview_data(self) -> Dict[str, Any]:
        """Get high-level overview data for all locations"""
        
        stats = self.hierarchy_manager.get_location_stats()
        
        # Recent activity (simulated)
        recent_activity = [
            {
                "timestamp": datetime.now() - timedelta(minutes=5),
                "type": "order_completed",
                "location": "Downtown Store",
                "details": "Order #12345 completed - $24.99"
            },
            {
                "timestamp": datetime.now() - timedelta(minutes=12),
                "type": "staff_login",
                "location": "Mall Location",
                "details": "Manager John Smith logged in"
            },
            {
                "timestamp": datetime.now() - timedelta(minutes=18),
                "type": "system_alert",
                "location": "Express #3",
                "details": "Voice system temporarily offline"
            }
        ]
        
        # Top performing locations
        all_locations = list(self.hierarchy_manager.locations.values())
        top_performers = sorted(
            [l for l in all_locations if l.monthly_revenue > 0],
            key=lambda x: x.monthly_revenue,
            reverse=True
        )[:5]
        
        return {
            "summary_stats": stats,
            "recent_activity": recent_activity,
            "top_performers": [
                {
                    "location_id": loc.location_id,
                    "name": loc.name,
                    "revenue": loc.monthly_revenue,
                    "orders": loc.daily_orders,
                    "rating": loc.customer_rating
                }
                for loc in top_performers
            ],
            "alerts": self._get_system_alerts(),
            "system_health": self._get_system_health_summary()
        }
    
    def get_location_details(self, location_id: str) -> Dict[str, Any]:
        """Get detailed information for a specific location"""
        
        if location_id not in self.hierarchy_manager.locations:
            return {"error": "Location not found"}
        
        location = self.hierarchy_manager.locations[location_id]
        hierarchy = self.hierarchy_manager.get_location_hierarchy(location_id)
        config = self.config_manager.get_location_config(location_id, self.hierarchy_manager)
        
        # Simulated real-time metrics
        real_time_metrics = {
            "current_orders": 7,
            "staff_on_duty": 4,
            "avg_wait_time": 3.2,
            "voice_system_status": "online",
            "pos_system_status": "online",
            "last_order_time": datetime.now() - timedelta(minutes=2)
        }
        
        # Recent orders (simulated)
        recent_orders = [
            {
                "order_id": f"ORD{i:04d}",
                "timestamp": datetime.now() - timedelta(minutes=i*3),
                "amount": 15.99 + (i * 2.5),
                "status": "completed" if i > 2 else "preparing",
                "channel": "voice" if i % 2 == 0 else "mobile"
            }
            for i in range(1, 11)
        ]
        
        return {
            "location": location,
            "hierarchy": hierarchy,
            "configuration": config,
            "real_time_metrics": real_time_metrics,
            "recent_orders": recent_orders,
            "performance_trends": self._get_performance_trends(location_id),
            "staff_status": self._get_staff_status(location_id)
        }
    
    def get_group_summary(self, group_id: str) -> Dict[str, Any]:
        """Get summary for a location group"""
        
        if group_id not in self.hierarchy_manager.groups:
            return {"error": "Group not found"}
        
        group = self.hierarchy_manager.groups[group_id]
        locations = self.hierarchy_manager.get_locations_in_group(group_id, recursive=True)
        stats = self.hierarchy_manager.get_location_stats(group_id)
        
        # Performance comparison
        location_performance = []
        for location in locations:
            location_performance.append({
                "location_id": location.location_id,
                "name": location.name,
                "revenue": location.monthly_revenue,
                "orders": location.daily_orders,
                "rating": location.customer_rating,
                "efficiency_score": self._calculate_efficiency_score(location)
            })
        
        location_performance.sort(key=lambda x: x["efficiency_score"], reverse=True)
        
        return {
            "group": group,
            "stats": stats,
            "location_count": len(locations),
            "location_performance": location_performance,
            "group_trends": self._get_group_trends(group_id),
            "comparative_analysis": self._get_comparative_analysis(locations)
        }
    
    def _get_system_alerts(self) -> List[Dict[str, Any]]:
        """Get current system alerts"""
        return [
            {
                "alert_id": "alert_001",
                "severity": "warning",
                "title": "Voice System Latency",
                "message": "Express #3 experiencing high voice response times",
                "location": "Express #3",
                "timestamp": datetime.now() - timedelta(minutes=15)
            },
            {
                "alert_id": "alert_002",
                "severity": "info",
                "title": "New Location Setup",
                "message": "Airport Location setup 85% complete",
                "location": "Airport Location",
                "timestamp": datetime.now() - timedelta(hours=2)
            }
        ]
    
    def _get_system_health_summary(self) -> Dict[str, Any]:
        """Get overall system health summary"""
        
        total_locations = len(self.hierarchy_manager.locations)
        active_locations = len([
            l for l in self.hierarchy_manager.locations.values() 
            if l.status == LocationStatus.ACTIVE
        ])
        
        return {
            "overall_health": "good",
            "uptime_percentage": 99.2,
            "active_locations": active_locations,
            "total_locations": total_locations,
            "systems_online": {
                "voice_processing": 98.5,
                "pos_integration": 99.8,
                "payment_processing": 99.9,
                "order_management": 99.1
            }
        }
    
    def _get_performance_trends(self, location_id: str) -> Dict[str, Any]:
        """Get performance trends for a location"""
        
        # Simulated trend data
        return {
            "revenue_trend": {
                "current_month": 15420.50,
                "last_month": 14250.30,
                "growth_rate": 8.2,
                "trend": "increasing"
            },
            "order_volume_trend": {
                "current_week": 342,
                "last_week": 315,
                "growth_rate": 8.6,
                "trend": "increasing"
            },
            "customer_satisfaction": {
                "current_rating": 4.3,
                "last_month_rating": 4.1,
                "improvement": 0.2,
                "trend": "improving"
            }
        }
    
    def _get_staff_status(self, location_id: str) -> List[Dict[str, Any]]:
        """Get current staff status for a location"""
        
        # Simulated staff data
        return [
            {
                "staff_id": "staff_001",
                "name": "Alice Johnson",
                "role": "Manager",
                "status": "on_duty",
                "shift_start": "08:00",
                "shift_end": "16:00",
                "orders_handled": 15
            },
            {
                "staff_id": "staff_002",
                "name": "Bob Wilson",
                "role": "Cashier",
                "status": "on_duty",
                "shift_start": "09:00",
                "shift_end": "17:00",
                "orders_handled": 23
            },
            {
                "staff_id": "staff_003",
                "name": "Carol Davis",
                "role": "Kitchen",
                "status": "on_break",
                "shift_start": "10:00",
                "shift_end": "18:00",
                "orders_handled": 8
            }
        ]
    
    def _calculate_efficiency_score(self, location: RestaurantLocation) -> float:
        """Calculate efficiency score for a location"""
        
        # Simple efficiency calculation based on multiple factors
        revenue_factor = min(location.monthly_revenue / 20000, 1.0) * 40
        rating_factor = (location.customer_rating / 5.0) * 30
        order_factor = min(location.daily_orders / 100, 1.0) * 30
        
        return revenue_factor + rating_factor + order_factor
    
    def _get_group_trends(self, group_id: str) -> Dict[str, Any]:
        """Get trends for a group"""
        
        return {
            "revenue_growth": 12.5,
            "customer_acquisition": 8.3,
            "efficiency_improvement": 15.2,
            "expansion_rate": 25.0
        }
    
    def _get_comparative_analysis(self, locations: List[RestaurantLocation]) -> Dict[str, Any]:
        """Get comparative analysis for locations"""
        
        if not locations:
            return {}
        
        revenues = [l.monthly_revenue for l in locations if l.monthly_revenue > 0]
        ratings = [l.customer_rating for l in locations if l.customer_rating > 0]
        orders = [l.daily_orders for l in locations if l.daily_orders > 0]
        
        return {
            "revenue_distribution": {
                "min": min(revenues) if revenues else 0,
                "max": max(revenues) if revenues else 0,
                "avg": sum(revenues) / len(revenues) if revenues else 0,
                "median": sorted(revenues)[len(revenues)//2] if revenues else 0
            },
            "rating_distribution": {
                "min": min(ratings) if ratings else 0,
                "max": max(ratings) if ratings else 0,
                "avg": sum(ratings) / len(ratings) if ratings else 0
            },
            "performance_categories": {
                "high_performers": len([l for l in locations if self._calculate_efficiency_score(l) > 80]),
                "average_performers": len([l for l in locations if 60 <= self._calculate_efficiency_score(l) <= 80]),
                "needs_improvement": len([l for l in locations if self._calculate_efficiency_score(l) < 60])
            }
        }

# ================================
# MAIN MANAGER CLASS
# ================================

class MultiLocationManager:
    """Main class for multi-location management"""
    
    def __init__(self):
        self.hierarchy_manager = LocationHierarchyManager()
        self.config_manager = ConfigurationManager()
        self.dashboard = MultiLocationDashboard(self.hierarchy_manager, self.config_manager)
        
        logger.info("Multi-Location Manager initialized")
    
    async def setup_sample_locations(self):
        """Set up sample locations for demonstration"""
        
        # Create sample groups
        region_east = LocationGroup(
            group_id="region_east",
            name="East Region",
            group_type="region",
            manager_id="manager_001"
        )
        
        district_ny = LocationGroup(
            group_id="district_ny",
            name="New York District",
            group_type="district",
            parent_group_id="region_east",
            manager_id="manager_002"
        )
        
        self.hierarchy_manager.create_location_group(region_east)
        self.hierarchy_manager.create_location_group(district_ny)
        
        # Create sample locations
        locations = [
            RestaurantLocation(
                location_id="loc_001",
                name="Downtown Flagship",
                address=LocationAddress(
                    street="123 Main St",
                    city="New York",
                    state="NY",
                    zip_code="10001",
                    latitude=40.7128,
                    longitude=-74.0060
                ),
                location_type=LocationType.FLAGSHIP,
                status=LocationStatus.ACTIVE,
                region_id="region_east",
                district_id="district_ny",
                seating_capacity=80,
                drive_thru_enabled=False,
                monthly_revenue=25000.0,
                avg_order_value=18.50,
                daily_orders=150,
                customer_rating=4.5,
                setup_completed=True
            ),
            RestaurantLocation(
                location_id="loc_002",
                name="Mall Express",
                address=LocationAddress(
                    street="456 Shopping Center",
                    city="New York",
                    state="NY",
                    zip_code="10002"
                ),
                location_type=LocationType.EXPRESS,
                status=LocationStatus.ACTIVE,
                region_id="region_east",
                district_id="district_ny",
                seating_capacity=20,
                drive_thru_enabled=False,
                monthly_revenue=18000.0,
                avg_order_value=12.75,
                daily_orders=95,
                customer_rating=4.2,
                setup_completed=True
            ),
            RestaurantLocation(
                location_id="loc_003",
                name="Suburban Drive-Thru",
                address=LocationAddress(
                    street="789 Suburban Ave",
                    city="Brooklyn",
                    state="NY",
                    zip_code="11201"
                ),
                location_type=LocationType.STANDARD,
                status=LocationStatus.ACTIVE,
                region_id="region_east",
                district_id="district_ny",
                seating_capacity=40,
                drive_thru_enabled=True,
                monthly_revenue=22000.0,
                avg_order_value=16.25,
                daily_orders=125,
                customer_rating=4.3,
                setup_completed=True
            )
        ]
        
        # Add locations
        for location in locations:
            self.hierarchy_manager.add_location(location)
        
        # Create sample configurations
        voice_config = self.config_manager.create_voice_system_config(
            "Standard Voice Config",
            ["region_east"]
        )
        
        ops_config = self.config_manager.create_operational_config(
            "Standard Operations Config",
            ["global"]
        )
        
        self.config_manager.add_configuration(voice_config)
        self.config_manager.add_configuration(ops_config)
        
        logger.info("Sample locations and configurations created")
    
    def get_management_summary(self) -> Dict[str, Any]:
        """Get comprehensive management summary"""
        
        overview = self.dashboard.get_overview_data()
        
        # Group summaries
        group_summaries = {}
        for group_id, group in self.hierarchy_manager.groups.items():
            group_summaries[group_id] = self.dashboard.get_group_summary(group_id)
        
        return {
            "overview": overview,
            "group_summaries": group_summaries,
            "total_configurations": len(self.config_manager.configurations),
            "system_status": "operational",
            "last_updated": datetime.now().isoformat()
        }

# ================================
# DEMO FUNCTION
# ================================

async def demo_multi_location_management():
    """Demonstrate multi-location management capabilities"""
    print("🏢 Multi-Location Management Demo")
    print("=" * 50)
    
    # Initialize manager
    manager = MultiLocationManager()
    
    # Setup sample data
    print("1. Setting up sample locations...")
    await manager.setup_sample_locations()
    
    print(f"   ✅ Created {len(manager.hierarchy_manager.locations)} locations")
    print(f"   ✅ Created {len(manager.hierarchy_manager.groups)} location groups")
    print(f"   ✅ Created {len(manager.config_manager.configurations)} configurations")
    
    # Show management summary
    print("\n2. Management Summary:")
    summary = manager.get_management_summary()
    
    overview = summary["overview"]["summary_stats"]
    print(f"   Total Locations: {overview['total_locations']}")
    print(f"   Active Locations: {overview['active_locations']}")
    print(f"   Monthly Revenue: ${overview['total_monthly_revenue']:,.2f}")
    print(f"   Daily Orders: {overview['total_daily_orders']}")
    print(f"   Average Rating: {overview['avg_customer_rating']:.1f}/5.0")
    
    # Show location details
    print("\n3. Location Details:")
    for location_id in list(manager.hierarchy_manager.locations.keys())[:2]:
        location_details = manager.dashboard.get_location_details(location_id)
        location = location_details["location"]
        metrics = location_details["real_time_metrics"]
        
        print(f"\n   📍 {location.name}")
        print(f"      Type: {location.location_type.value}")
        print(f"      Status: {location.status.value}")
        print(f"      Current Orders: {metrics['current_orders']}")
        print(f"      Staff on Duty: {metrics['staff_on_duty']}")
        print(f"      Voice System: {metrics['voice_system_status']}")
    
    # Show group performance
    print("\n4. Group Performance:")
    for group_id, group_summary in summary["group_summaries"].items():
        if "error" not in group_summary:
            group = group_summary["group"]
            stats = group_summary["stats"]
            
            print(f"\n   🏬 {group.name}")
            print(f"      Locations: {group_summary['location_count']}")
            print(f"      Revenue: ${stats['total_monthly_revenue']:,.2f}")
            print(f"      Utilization: {stats['utilization_rate']:.1%}")
    
    # Show system health
    print("\n5. System Health:")
    health = summary["overview"]["system_health"]
    print(f"   Overall Health: {health['overall_health']}")
    print(f"   Uptime: {health['uptime_percentage']}%")
    
    systems = health["systems_online"]
    for system, uptime in systems.items():
        status_emoji = "✅" if uptime > 99 else "⚠️" if uptime > 95 else "❌"
        print(f"   {status_emoji} {system.replace('_', ' ').title()}: {uptime}%")
    
    print("\n✅ Multi-Location Management Demonstrated!")
    print("   - Hierarchical location organization")
    print("   - Centralized configuration management")
    print("   - Real-time performance monitoring")
    print("   - Group-based analytics and reporting")
    print("   - System health tracking")

if __name__ == "__main__":
    asyncio.run(demo_multi_location_management())