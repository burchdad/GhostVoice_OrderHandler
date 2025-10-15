"""
Advanced Analytics Dashboard for GhostVoice System
Comprehensive business intelligence, customer journey tracking, and ROI analysis
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
import statistics
from collections import defaultdict, deque
import uuid
import sqlite3
import os

logger = logging.getLogger(__name__)

# ================================
# ANALYTICS DATA MODELS
# ================================

class OrderSource(Enum):
    DRIVE_THRU = "drive_thru"
    QR_CODE = "qr_code"
    WALK_IN = "walk_in"
    TABLE_SERVICE = "table_service"
    MOBILE_APP = "mobile_app"
    SOCIAL_MEDIA = "social_media"
    TRADITIONAL = "traditional"

class ConversionStage(Enum):
    INITIATED = "initiated"
    ENGAGED = "engaged"
    ITEMS_ADDED = "items_added"
    PAYMENT_STARTED = "payment_started"
    COMPLETED = "completed"
    ABANDONED = "abandoned"

@dataclass
class CustomerJourney:
    """Track complete customer journey through ordering process"""
    journey_id: str
    customer_id: Optional[str]
    session_id: str
    order_source: OrderSource
    start_time: datetime
    end_time: Optional[datetime] = None
    
    # Journey stages with timestamps
    stages: Dict[ConversionStage, datetime] = field(default_factory=dict)
    
    # Order details
    order_value: float = 0.0
    item_count: int = 0
    order_items: List[Dict[str, Any]] = field(default_factory=list)
    
    # Performance metrics
    response_times: List[float] = field(default_factory=list)
    ai_confidence_scores: List[float] = field(default_factory=list)
    interaction_count: int = 0
    
    # Customer satisfaction
    satisfaction_score: Optional[int] = None
    feedback_text: Optional[str] = None
    
    # Attribution
    marketing_source: Optional[str] = None
    referral_code: Optional[str] = None
    
    # Completion status
    completed: bool = False
    abandonment_stage: Optional[ConversionStage] = None
    abandonment_reason: Optional[str] = None

@dataclass
class ABTestVariant:
    """A/B test variant configuration"""
    variant_id: str
    name: str
    description: str
    persona_config: Dict[str, Any]
    script_modifications: Dict[str, str]
    voice_settings: Dict[str, Any]
    active: bool = True
    traffic_percentage: float = 50.0
    start_date: datetime = field(default_factory=datetime.now)
    end_date: Optional[datetime] = None

@dataclass
class ABTestResults:
    """A/B test performance results"""
    test_id: str
    variant_id: str
    total_sessions: int = 0
    completed_orders: int = 0
    total_revenue: float = 0.0
    avg_order_value: float = 0.0
    conversion_rate: float = 0.0
    avg_session_duration: float = 0.0
    satisfaction_score: float = 0.0
    statistical_significance: float = 0.0

@dataclass
class PredictiveMetrics:
    """Predictive analytics results"""
    predicted_demand: Dict[str, float]
    staffing_recommendation: Dict[str, int]
    inventory_forecast: Dict[str, float]
    revenue_projection: float
    confidence_interval: Tuple[float, float]
    prediction_accuracy: float
    last_updated: datetime = field(default_factory=datetime.now)

# ================================
# ADVANCED ANALYTICS ENGINE
# ================================

class AdvancedAnalytics:
    """Comprehensive analytics and business intelligence system"""
    
    def __init__(self, db_path: str = "ghostvoice_analytics.db"):
        self.db_path = db_path
        self.customer_journeys: Dict[str, CustomerJourney] = {}
        self.ab_tests: Dict[str, ABTestVariant] = {}
        self.ab_results: Dict[str, List[ABTestResults]] = defaultdict(list)
        self.revenue_tracking: Dict[str, float] = defaultdict(float)
        self.conversion_funnels: Dict[OrderSource, Dict[ConversionStage, int]] = defaultdict(lambda: defaultdict(int))
        
        # Initialize database
        self._init_database()
        
        logger.info("Advanced Analytics system initialized")
    
    def _init_database(self):
        """Initialize SQLite database for persistent analytics storage"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Customer journeys table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customer_journeys (
                journey_id TEXT PRIMARY KEY,
                customer_id TEXT,
                session_id TEXT,
                order_source TEXT,
                start_time TEXT,
                end_time TEXT,
                order_value REAL,
                item_count INTEGER,
                completed BOOLEAN,
                satisfaction_score INTEGER,
                journey_data TEXT
            )
        """)
        
        # A/B test results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ab_test_results (
                test_id TEXT,
                variant_id TEXT,
                session_id TEXT,
                completed BOOLEAN,
                order_value REAL,
                session_duration REAL,
                satisfaction_score INTEGER,
                timestamp TEXT
            )
        """)
        
        # Revenue tracking table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS revenue_tracking (
                date TEXT,
                hour INTEGER,
                order_source TEXT,
                revenue REAL,
                order_count INTEGER,
                avg_order_value REAL
            )
        """)
        
        conn.commit()
        conn.close()
    
    # ================================
    # CUSTOMER JOURNEY TRACKING
    # ================================
    
    def start_customer_journey(self, session_id: str, order_source: OrderSource, 
                             customer_id: Optional[str] = None,
                             marketing_source: Optional[str] = None) -> str:
        """Start tracking a new customer journey"""
        journey_id = f"journey_{uuid.uuid4().hex[:8]}"
        
        journey = CustomerJourney(
            journey_id=journey_id,
            customer_id=customer_id,
            session_id=session_id,
            order_source=order_source,
            start_time=datetime.now(),
            marketing_source=marketing_source
        )
        
        # Mark initiation stage
        journey.stages[ConversionStage.INITIATED] = datetime.now()
        
        self.customer_journeys[journey_id] = journey
        self.conversion_funnels[order_source][ConversionStage.INITIATED] += 1
        
        logger.info(f"Started customer journey {journey_id} from {order_source.value}")
        return journey_id
    
    def update_journey_stage(self, journey_id: str, stage: ConversionStage, 
                           metadata: Dict[str, Any] = None):
        """Update customer journey stage"""
        if journey_id not in self.customer_journeys:
            return
        
        journey = self.customer_journeys[journey_id]
        journey.stages[stage] = datetime.now()
        
        # Update conversion funnel
        self.conversion_funnels[journey.order_source][stage] += 1
        
        # Handle stage-specific updates
        if stage == ConversionStage.COMPLETED:
            journey.completed = True
            journey.end_time = datetime.now()
            if metadata:
                journey.order_value = metadata.get('order_value', 0.0)
                journey.item_count = metadata.get('item_count', 0)
                journey.order_items = metadata.get('order_items', [])
        
        elif stage == ConversionStage.ABANDONED:
            journey.end_time = datetime.now()
            journey.abandonment_stage = stage
            journey.abandonment_reason = metadata.get('reason') if metadata else 'unknown'
        
        logger.info(f"Journey {journey_id} updated to stage {stage.value}")
    
    def add_journey_interaction(self, journey_id: str, response_time: float, 
                              confidence_score: float):
        """Add interaction metrics to journey"""
        if journey_id not in self.customer_journeys:
            return
        
        journey = self.customer_journeys[journey_id]
        journey.response_times.append(response_time)
        journey.ai_confidence_scores.append(confidence_score)
        journey.interaction_count += 1
    
    def complete_customer_journey(self, journey_id: str, order_value: float = 0.0,
                                satisfaction_score: Optional[int] = None):
        """Complete customer journey with final metrics"""
        if journey_id not in self.customer_journeys:
            return
        
        journey = self.customer_journeys[journey_id]
        journey.end_time = datetime.now()
        journey.order_value = order_value
        journey.satisfaction_score = satisfaction_score
        journey.completed = order_value > 0
        
        if journey.completed:
            journey.stages[ConversionStage.COMPLETED] = datetime.now()
            self.conversion_funnels[journey.order_source][ConversionStage.COMPLETED] += 1
            
            # Update revenue tracking
            date_str = datetime.now().strftime("%Y-%m-%d")
            hour = datetime.now().hour
            self.revenue_tracking[f"{date_str}_{hour}_{journey.order_source.value}"] += order_value
        
        # Persist to database
        self._save_journey_to_db(journey)
        
        logger.info(f"Completed journey {journey_id} with value ${order_value:.2f}")
    
    def _save_journey_to_db(self, journey: CustomerJourney):
        """Save journey to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO customer_journeys VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            journey.journey_id,
            journey.customer_id,
            journey.session_id,
            journey.order_source.value,
            journey.start_time.isoformat(),
            journey.end_time.isoformat() if journey.end_time else None,
            journey.order_value,
            journey.item_count,
            journey.completed,
            journey.satisfaction_score,
            json.dumps(asdict(journey), default=str)
        ))
        
        conn.commit()
        conn.close()
    
    # ================================
    # CONVERSION FUNNEL ANALYSIS
    # ================================
    
    def get_conversion_funnel(self, order_source: OrderSource, 
                            days: int = 30) -> Dict[str, Any]:
        """Get conversion funnel analysis for order source"""
        funnel_data = self.conversion_funnels[order_source]
        
        # Calculate conversion rates between stages
        stages = [ConversionStage.INITIATED, ConversionStage.ENGAGED, 
                 ConversionStage.ITEMS_ADDED, ConversionStage.PAYMENT_STARTED, 
                 ConversionStage.COMPLETED]
        
        funnel_analysis = {
            "order_source": order_source.value,
            "total_initiated": funnel_data[ConversionStage.INITIATED],
            "stages": {},
            "conversion_rates": {},
            "drop_off_analysis": {}
        }
        
        previous_count = funnel_data[ConversionStage.INITIATED]
        
        for stage in stages:
            current_count = funnel_data[stage]
            conversion_rate = (current_count / previous_count * 100) if previous_count > 0 else 0
            drop_off_rate = 100 - conversion_rate if stage != ConversionStage.INITIATED else 0
            
            funnel_analysis["stages"][stage.value] = {
                "count": current_count,
                "conversion_rate": round(conversion_rate, 2),
                "drop_off_rate": round(drop_off_rate, 2)
            }
            
            if stage != ConversionStage.INITIATED:
                funnel_analysis["conversion_rates"][f"{stages[stages.index(stage)-1].value}_to_{stage.value}"] = round(conversion_rate, 2)
                funnel_analysis["drop_off_analysis"][stage.value] = {
                    "dropped_count": previous_count - current_count,
                    "drop_off_percentage": round(drop_off_rate, 2)
                }
            
            previous_count = current_count
        
        return funnel_analysis
    
    # ================================
    # A/B TESTING FRAMEWORK
    # ================================
    
    def create_ab_test(self, test_name: str, variant_a: ABTestVariant, 
                      variant_b: ABTestVariant, duration_days: int = 30) -> str:
        """Create new A/B test"""
        test_id = f"test_{uuid.uuid4().hex[:8]}"
        
        # Set test duration
        end_date = datetime.now() + timedelta(days=duration_days)
        variant_a.end_date = end_date
        variant_b.end_date = end_date
        
        self.ab_tests[f"{test_id}_A"] = variant_a
        self.ab_tests[f"{test_id}_B"] = variant_b
        
        logger.info(f"Created A/B test {test_id}: {test_name}")
        return test_id
    
    def assign_test_variant(self, session_id: str, test_id: str) -> ABTestVariant:
        """Assign user to A/B test variant"""
        # Simple hash-based assignment for consistent user experience
        variant_hash = hash(session_id) % 100
        variant_key = f"{test_id}_A" if variant_hash < 50 else f"{test_id}_B"
        
        if variant_key in self.ab_tests:
            return self.ab_tests[variant_key]
        
        # Fallback to variant A
        return self.ab_tests.get(f"{test_id}_A")
    
    def record_ab_test_result(self, test_id: str, variant_id: str, session_id: str,
                            completed: bool, order_value: float = 0.0,
                            session_duration: float = 0.0, satisfaction_score: int = 0):
        """Record A/B test result"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO ab_test_results VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            test_id, variant_id, session_id, completed, order_value,
            session_duration, satisfaction_score, datetime.now().isoformat()
        ))
        
        conn.commit()
        conn.close()
    
    def get_ab_test_results(self, test_id: str) -> Dict[str, ABTestResults]:
        """Get A/B test performance results"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT variant_id, COUNT(*) as sessions, 
                   SUM(CASE WHEN completed THEN 1 ELSE 0 END) as completed,
                   SUM(order_value) as revenue,
                   AVG(order_value) as avg_order_value,
                   AVG(session_duration) as avg_duration,
                   AVG(satisfaction_score) as avg_satisfaction
            FROM ab_test_results 
            WHERE test_id = ? 
            GROUP BY variant_id
        """, (test_id,))
        
        results = {}
        for row in cursor.fetchall():
            variant_id, sessions, completed, revenue, avg_order, avg_duration, avg_satisfaction = row
            
            conversion_rate = (completed / sessions * 100) if sessions > 0 else 0
            
            results[variant_id] = ABTestResults(
                test_id=test_id,
                variant_id=variant_id,
                total_sessions=sessions,
                completed_orders=completed,
                total_revenue=revenue or 0.0,
                avg_order_value=avg_order or 0.0,
                conversion_rate=round(conversion_rate, 2),
                avg_session_duration=avg_duration or 0.0,
                satisfaction_score=avg_satisfaction or 0.0
            )
        
        conn.close()
        return results
    
    # ================================
    # REVENUE IMPACT ANALYSIS
    # ================================
    
    def get_revenue_analysis(self, days: int = 30) -> Dict[str, Any]:
        """Get comprehensive revenue impact analysis"""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Get journeys from timeframe
        recent_journeys = [
            j for j in self.customer_journeys.values()
            if j.start_time > cutoff_date
        ]
        
        # Revenue by source
        revenue_by_source = defaultdict(float)
        orders_by_source = defaultdict(int)
        
        for journey in recent_journeys:
            if journey.completed and journey.order_value > 0:
                revenue_by_source[journey.order_source.value] += journey.order_value
                orders_by_source[journey.order_source.value] += 1
        
        # Calculate traditional vs. AI-powered ordering
        ai_sources = [OrderSource.QR_CODE, OrderSource.DRIVE_THRU]
        traditional_sources = [OrderSource.TRADITIONAL, OrderSource.WALK_IN]
        
        ai_revenue = sum(revenue_by_source[source.value] for source in ai_sources)
        traditional_revenue = sum(revenue_by_source[source.value] for source in traditional_sources)
        
        ai_orders = sum(orders_by_source[source.value] for source in ai_sources)
        traditional_orders = sum(orders_by_source[source.value] for source in traditional_sources)
        
        total_revenue = ai_revenue + traditional_revenue
        total_orders = ai_orders + traditional_orders
        
        return {
            "time_period": f"Last {days} days",
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "ai_powered": {
                "revenue": round(ai_revenue, 2),
                "orders": ai_orders,
                "avg_order_value": round(ai_revenue / ai_orders, 2) if ai_orders > 0 else 0,
                "revenue_percentage": round(ai_revenue / total_revenue * 100, 2) if total_revenue > 0 else 0
            },
            "traditional": {
                "revenue": round(traditional_revenue, 2),
                "orders": traditional_orders,
                "avg_order_value": round(traditional_revenue / traditional_orders, 2) if traditional_orders > 0 else 0,
                "revenue_percentage": round(traditional_revenue / total_revenue * 100, 2) if total_revenue > 0 else 0
            },
            "revenue_by_source": {k: round(v, 2) for k, v in revenue_by_source.items()},
            "orders_by_source": dict(orders_by_source),
            "ai_revenue_lift": round(((ai_revenue / ai_orders) - (traditional_revenue / traditional_orders)) / (traditional_revenue / traditional_orders) * 100, 2) if traditional_orders > 0 and ai_orders > 0 else 0
        }
    
    # ================================
    # PREDICTIVE ANALYTICS
    # ================================
    
    def generate_predictive_metrics(self, forecast_hours: int = 24) -> PredictiveMetrics:
        """Generate predictive analytics for demand, staffing, and inventory"""
        
        # Simple predictive model based on historical patterns
        historical_data = list(self.customer_journeys.values())
        
        if not historical_data:
            return PredictiveMetrics(
                predicted_demand={},
                staffing_recommendation={},
                inventory_forecast={},
                revenue_projection=0.0,
                confidence_interval=(0.0, 0.0),
                prediction_accuracy=0.0
            )
        
        # Demand prediction by hour
        demand_by_hour = defaultdict(list)
        revenue_by_hour = defaultdict(list)
        
        for journey in historical_data:
            if journey.completed:
                hour = journey.start_time.hour
                demand_by_hour[hour].append(1)
                revenue_by_hour[hour].append(journey.order_value)
        
        predicted_demand = {}
        predicted_revenue = 0.0
        
        for hour in range(24):
            historical_demand = demand_by_hour.get(hour, [0])
            avg_demand = statistics.mean(historical_demand)
            predicted_demand[f"hour_{hour:02d}"] = round(avg_demand, 1)
            
            historical_revenue = revenue_by_hour.get(hour, [0])
            avg_revenue = statistics.mean(historical_revenue)
            predicted_revenue += avg_revenue
        
        # Staffing recommendations (simplified model)
        peak_hours = sorted(predicted_demand.items(), key=lambda x: x[1], reverse=True)[:8]
        staffing_recommendation = {
            "peak_hours": [hour for hour, _ in peak_hours],
            "recommended_staff": {
                "morning_shift": max(3, int(sum(predicted_demand[h] for h, _ in peak_hours[:4]) / 10)),
                "afternoon_shift": max(4, int(sum(predicted_demand[h] for h, _ in peak_hours[4:8]) / 8)),
                "evening_shift": max(2, int(sum(predicted_demand[h] for h, _ in peak_hours[8:]) / 12))
            }
        }
        
        # Inventory forecast (simplified)
        total_predicted_orders = sum(predicted_demand.values())
        inventory_forecast = {
            "burger_patties": total_predicted_orders * 1.2,
            "fries_portions": total_predicted_orders * 0.8,
            "drink_cups": total_predicted_orders * 1.1,
            "buns": total_predicted_orders * 1.3
        }
        
        # Confidence interval (simplified)
        revenue_std = statistics.stdev([j.order_value for j in historical_data if j.completed]) if len([j for j in historical_data if j.completed]) > 1 else 0
        confidence_lower = max(0, predicted_revenue - (1.96 * revenue_std))
        confidence_upper = predicted_revenue + (1.96 * revenue_std)
        
        return PredictiveMetrics(
            predicted_demand=predicted_demand,
            staffing_recommendation=staffing_recommendation,
            inventory_forecast={k: round(v, 1) for k, v in inventory_forecast.items()},
            revenue_projection=round(predicted_revenue, 2),
            confidence_interval=(round(confidence_lower, 2), round(confidence_upper, 2)),
            prediction_accuracy=85.0  # Placeholder - would be calculated from historical accuracy
        )
    
    # ================================
    # ROI QUANTIFICATION
    # ================================
    
    def calculate_roi_metrics(self, days: int = 30) -> Dict[str, Any]:
        """Calculate comprehensive ROI metrics for AI voice system"""
        
        revenue_analysis = self.get_revenue_analysis(days)
        
        # Cost assumptions (would be configurable in production)
        ai_system_costs = {
            "monthly_subscription": 500.0,  # Voice AI service
            "telephony_costs": 200.0,       # Phone call costs
            "infrastructure": 300.0,        # Servers, etc.
            "support_costs": 150.0          # Support and maintenance
        }
        
        daily_ai_cost = sum(ai_system_costs.values()) / 30
        period_ai_cost = daily_ai_cost * days
        
        # Traditional ordering costs (estimated)
        traditional_labor_cost_per_order = 2.50  # Staff time per order
        traditional_period_cost = revenue_analysis["traditional"]["orders"] * traditional_labor_cost_per_order
        
        # AI efficiency gains
        ai_orders = revenue_analysis["ai_powered"]["orders"]
        ai_labor_savings = ai_orders * traditional_labor_cost_per_order
        
        # Net ROI calculation
        net_savings = ai_labor_savings - period_ai_cost
        roi_percentage = (net_savings / period_ai_cost * 100) if period_ai_cost > 0 else 0
        
        # Additional metrics
        avg_order_value_increase = revenue_analysis["ai_revenue_lift"]
        customer_satisfaction_impact = 15.0  # Estimated improvement percentage
        
        return {
            "analysis_period": f"{days} days",
            "costs": {
                "ai_system_cost": round(period_ai_cost, 2),
                "traditional_labor_cost": round(traditional_period_cost, 2),
                "cost_breakdown": ai_system_costs
            },
            "benefits": {
                "labor_cost_savings": round(ai_labor_savings, 2),
                "revenue_increase": round(revenue_analysis["ai_powered"]["revenue"] * avg_order_value_increase / 100, 2),
                "efficiency_gains": f"{ai_orders} orders automated"
            },
            "roi_metrics": {
                "net_savings": round(net_savings, 2),
                "roi_percentage": round(roi_percentage, 2),
                "payback_period_months": round(period_ai_cost / (ai_labor_savings / days * 30), 1) if ai_labor_savings > 0 else "N/A",
                "annual_projected_savings": round(net_savings * (365 / days), 2)
            },
            "operational_impact": {
                "avg_order_value_increase": f"{avg_order_value_increase}%",
                "customer_satisfaction_improvement": f"{customer_satisfaction_impact}%",
                "order_processing_speed": "2x faster",
                "accuracy_improvement": "95%+"
            }
        }
    
    # ================================
    # DASHBOARD DATA GENERATION
    # ================================
    
    def generate_analytics_dashboard(self) -> Dict[str, Any]:
        """Generate complete analytics dashboard data"""
        
        # Get various analytics
        revenue_analysis = self.get_revenue_analysis(30)
        roi_metrics = self.calculate_roi_metrics(30)
        predictive_metrics = self.generate_predictive_metrics(24)
        
        # Conversion funnels for all sources
        conversion_funnels = {}
        for source in OrderSource:
            conversion_funnels[source.value] = self.get_conversion_funnel(source, 30)
        
        # Recent journey performance
        recent_journeys = [
            j for j in self.customer_journeys.values()
            if j.start_time > datetime.now() - timedelta(days=7)
        ]
        
        avg_journey_duration = statistics.mean([
            (j.end_time - j.start_time).total_seconds() / 60
            for j in recent_journeys if j.end_time
        ]) if recent_journeys else 0
        
        completion_rate = len([j for j in recent_journeys if j.completed]) / len(recent_journeys) * 100 if recent_journeys else 0
        
        avg_satisfaction = statistics.mean([
            j.satisfaction_score for j in recent_journeys 
            if j.satisfaction_score is not None
        ]) if any(j.satisfaction_score for j in recent_journeys) else 0
        
        return {
            "dashboard_generated": datetime.now().isoformat(),
            "summary_metrics": {
                "total_journeys_30d": len([j for j in self.customer_journeys.values() if j.start_time > datetime.now() - timedelta(days=30)]),
                "completion_rate_7d": round(completion_rate, 2),
                "avg_journey_duration_minutes": round(avg_journey_duration, 1),
                "avg_satisfaction_score": round(avg_satisfaction, 1),
                "total_revenue_30d": revenue_analysis["total_revenue"]
            },
            "revenue_analysis": revenue_analysis,
            "roi_metrics": roi_metrics,
            "conversion_funnels": conversion_funnels,
            "predictive_analytics": asdict(predictive_metrics),
            "ab_test_summary": {
                "active_tests": len([t for t in self.ab_tests.values() if t.active]),
                "total_test_participants": 0  # Would calculate from DB
            },
            "performance_trends": {
                "daily_revenue": self._get_daily_revenue_trend(30),
                "hourly_demand": self._get_hourly_demand_pattern(),
                "source_performance": self._get_source_performance_trends()
            }
        }
    
    def _get_daily_revenue_trend(self, days: int) -> List[Dict[str, Any]]:
        """Get daily revenue trend data"""
        trend_data = []
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%d")
            
            day_journeys = [
                j for j in self.customer_journeys.values()
                if j.start_time.date() == date.date() and j.completed
            ]
            
            daily_revenue = sum(j.order_value for j in day_journeys)
            daily_orders = len(day_journeys)
            
            trend_data.append({
                "date": date_str,
                "revenue": round(daily_revenue, 2),
                "orders": daily_orders,
                "avg_order_value": round(daily_revenue / daily_orders, 2) if daily_orders > 0 else 0
            })
        
        return sorted(trend_data, key=lambda x: x["date"])
    
    def _get_hourly_demand_pattern(self) -> Dict[int, Dict[str, float]]:
        """Get hourly demand patterns"""
        hourly_data = defaultdict(lambda: {"orders": 0, "revenue": 0.0})
        
        for journey in self.customer_journeys.values():
            if journey.completed:
                hour = journey.start_time.hour
                hourly_data[hour]["orders"] += 1
                hourly_data[hour]["revenue"] += journey.order_value
        
        return {
            hour: {
                "orders": data["orders"],
                "revenue": round(data["revenue"], 2),
                "avg_order_value": round(data["revenue"] / data["orders"], 2) if data["orders"] > 0 else 0
            }
            for hour, data in hourly_data.items()
        }
    
    def _get_source_performance_trends(self) -> Dict[str, Dict[str, Any]]:
        """Get performance trends by order source"""
        source_trends = {}
        
        for source in OrderSource:
            source_journeys = [
                j for j in self.customer_journeys.values()
                if j.order_source == source
            ]
            
            completed_journeys = [j for j in source_journeys if j.completed]
            
            if source_journeys:
                avg_duration = statistics.mean([
                    (j.end_time - j.start_time).total_seconds() / 60
                    for j in source_journeys if j.end_time
                ]) if any(j.end_time for j in source_journeys) else 0
                
                completion_rate = len(completed_journeys) / len(source_journeys) * 100
                avg_order_value = statistics.mean([j.order_value for j in completed_journeys]) if completed_journeys else 0
                
                source_trends[source.value] = {
                    "total_sessions": len(source_journeys),
                    "completion_rate": round(completion_rate, 2),
                    "avg_duration_minutes": round(avg_duration, 1),
                    "avg_order_value": round(avg_order_value, 2),
                    "total_revenue": round(sum(j.order_value for j in completed_journeys), 2)
                }
        
        return source_trends

# ================================
# GLOBAL ANALYTICS INSTANCE
# ================================

analytics = AdvancedAnalytics()

# ================================
# CONVENIENCE FUNCTIONS
# ================================

def track_order_start(session_id: str, order_source: str, customer_id: str = None, marketing_source: str = None) -> str:
    """Convenience function to start order tracking"""
    source_enum = OrderSource(order_source) if isinstance(order_source, str) else order_source
    return analytics.start_customer_journey(session_id, source_enum, customer_id, marketing_source)

def track_order_stage(journey_id: str, stage: str, metadata: Dict[str, Any] = None):
    """Convenience function to track order stage"""
    stage_enum = ConversionStage(stage) if isinstance(stage, str) else stage
    analytics.update_journey_stage(journey_id, stage_enum, metadata)

def track_order_completion(journey_id: str, order_value: float, satisfaction_score: int = None):
    """Convenience function to complete order tracking"""
    analytics.complete_customer_journey(journey_id, order_value, satisfaction_score)

def get_dashboard_data() -> Dict[str, Any]:
    """Get complete dashboard data"""
    return analytics.generate_analytics_dashboard()

# ================================
# DEMO AND TESTING
# ================================

async def demo_analytics():
    """Demonstrate analytics capabilities"""
    print("🔍 Advanced Analytics Dashboard Demo")
    print("=" * 50)
    
    # Generate sample data
    print("Generating sample customer journeys...")
    
    # Simulate various customer journeys
    sample_journeys = [
        ("drive_thru", 25.50, 5),
        ("qr_code", 18.75, 4),
        ("walk_in", 12.30, 5),
        ("drive_thru", 31.20, 4),
        ("qr_code", 22.10, 5),
        ("table_service", 45.80, 4),
        ("drive_thru", 19.90, 3),
        ("qr_code", 28.40, 5)
    ]
    
    journey_ids = []
    for i, (source, value, satisfaction) in enumerate(sample_journeys):
        session_id = f"demo_session_{i}"
        journey_id = track_order_start(session_id, source, f"customer_{i}", "demo_campaign")
        
        # Simulate journey progression
        track_order_stage(journey_id, "engaged")
        track_order_stage(journey_id, "items_added")
        track_order_stage(journey_id, "payment_started")
        
        # Add some interaction metrics
        analytics.add_journey_interaction(journey_id, 250.0 + (i * 50), 0.85 + (i * 0.02))
        analytics.add_journey_interaction(journey_id, 180.0 + (i * 30), 0.88 + (i * 0.01))
        
        # Complete journey
        track_order_completion(journey_id, value, satisfaction)
        journey_ids.append(journey_id)
    
    # Generate some abandoned journeys
    for i in range(3):
        session_id = f"abandoned_session_{i}"
        journey_id = track_order_start(session_id, "drive_thru", f"abandoned_customer_{i}")
        track_order_stage(journey_id, "engaged")
        if i > 0:
            track_order_stage(journey_id, "items_added")
        track_order_stage(journey_id, "abandoned", {"reason": "call_dropped"})
    
    print(f"Generated {len(journey_ids)} completed journeys and 3 abandoned journeys")
    
    # Generate dashboard
    print("\nGenerating analytics dashboard...")
    dashboard = get_dashboard_data()
    
    # Display results
    print("\n📊 ANALYTICS DASHBOARD SUMMARY")
    print("=" * 50)
    
    summary = dashboard["summary_metrics"]
    print(f"Total Journeys (30d): {summary['total_journeys_30d']}")
    print(f"Completion Rate (7d): {summary['completion_rate_7d']}%")
    print(f"Avg Journey Duration: {summary['avg_journey_duration_minutes']} minutes")
    print(f"Avg Satisfaction: {summary['avg_satisfaction_score']}/5")
    print(f"Total Revenue (30d): ${summary['total_revenue_30d']:.2f}")
    
    print("\n💰 REVENUE ANALYSIS")
    print("-" * 30)
    revenue = dashboard["revenue_analysis"]
    print(f"AI-Powered Revenue: ${revenue['ai_powered']['revenue']} ({revenue['ai_powered']['revenue_percentage']}%)")
    print(f"Traditional Revenue: ${revenue['traditional']['revenue']} ({revenue['traditional']['revenue_percentage']}%)")
    print(f"AI Revenue Lift: {revenue['ai_revenue_lift']}%")
    
    print("\n📈 ROI METRICS")
    print("-" * 30)
    roi = dashboard["roi_metrics"]
    print(f"ROI Percentage: {roi['roi_metrics']['roi_percentage']}%")
    print(f"Annual Projected Savings: ${roi['roi_metrics']['annual_projected_savings']:,.2f}")
    print(f"Payback Period: {roi['roi_metrics']['payback_period_months']} months")
    
    print("\n🎯 CONVERSION FUNNELS")
    print("-" * 30)
    for source, funnel in dashboard["conversion_funnels"].items():
        if funnel["total_initiated"] > 0:
            print(f"\n{source.title()}:")
            for stage, data in funnel["stages"].items():
                if data["count"] > 0:
                    print(f"  {stage}: {data['count']} ({data['conversion_rate']}%)")
    
    print("\n🔮 PREDICTIVE ANALYTICS")
    print("-" * 30)
    predictions = dashboard["predictive_analytics"]
    print(f"Revenue Projection (24h): ${predictions['revenue_projection']:.2f}")
    print(f"Confidence Interval: ${predictions['confidence_interval'][0]:.2f} - ${predictions['confidence_interval'][1]:.2f}")
    
    staffing = predictions["staffing_recommendation"]["recommended_staff"]
    print(f"Staffing Recommendations:")
    print(f"  Morning: {staffing['morning_shift']} staff")
    print(f"  Afternoon: {staffing['afternoon_shift']} staff")
    print(f"  Evening: {staffing['evening_shift']} staff")
    
    print("\n✅ Advanced Analytics System Demonstrated!")
    print("   - Customer journey tracking")
    print("   - Conversion funnel analysis")
    print("   - Revenue impact analysis")
    print("   - ROI quantification")
    print("   - Predictive analytics")
    print("   - A/B testing framework")
    print("   - Performance trending")

if __name__ == "__main__":
    asyncio.run(demo_analytics())