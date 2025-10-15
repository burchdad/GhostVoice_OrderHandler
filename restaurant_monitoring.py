"""
Restaurant Operations Monitoring and Analytics
Specialized metrics and monitoring for drive-thru AI voice ordering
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

logger = logging.getLogger(__name__)

# ================================
# METRICS DATA MODELS
# ================================

@dataclass
class OrderMetrics:
    """Metrics for a single order"""
    session_id: str
    lane_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    
    # Timing metrics (in seconds)
    time_to_first_item: Optional[float] = None
    time_to_upsell: Optional[float] = None
    time_to_confirmation: Optional[float] = None
    total_order_time: Optional[float] = None
    
    # Order composition
    item_count: int = 0
    total_amount: float = 0.0
    upsell_offered: bool = False
    upsell_accepted: bool = False
    combo_purchased: bool = False
    
    # Quality metrics
    clarification_attempts: int = 0
    staff_interventions: int = 0
    order_modifications: int = 0
    customer_satisfaction_score: Optional[float] = None
    
    # Technical metrics
    audio_quality_score: Optional[float] = None
    speech_recognition_confidence: List[float] = field(default_factory=list)
    latency_samples: List[float] = field(default_factory=list)
    
    # Outcome
    completed_successfully: bool = False
    abandonment_reason: Optional[str] = None
    
    @property
    def average_confidence(self) -> float:
        return statistics.mean(self.speech_recognition_confidence) if self.speech_recognition_confidence else 0.0
    
    @property
    def average_latency_ms(self) -> float:
        return statistics.mean(self.latency_samples) if self.latency_samples else 0.0

@dataclass
class PerformanceMetrics:
    """Aggregate performance metrics"""
    period_start: datetime
    period_end: datetime
    
    # Volume metrics
    total_orders: int = 0
    completed_orders: int = 0
    abandoned_orders: int = 0
    staff_escalations: int = 0
    
    # Timing metrics (seconds)
    avg_order_time: float = 0.0
    avg_time_to_first_item: float = 0.0
    median_order_time: float = 0.0
    percentile_95_order_time: float = 0.0
    
    # Revenue metrics
    total_revenue: float = 0.0
    avg_order_value: float = 0.0
    upsell_conversion_rate: float = 0.0
    combo_attachment_rate: float = 0.0
    
    # Quality metrics
    completion_rate: float = 0.0
    avg_clarifications_per_order: float = 0.0
    avg_customer_satisfaction: float = 0.0
    avg_audio_quality: float = 0.0
    avg_speech_confidence: float = 0.0
    
    # Technical metrics
    avg_latency_ms: float = 0.0
    uptime_percentage: float = 0.0

@dataclass
class LaneMetrics:
    """Metrics per drive-thru lane"""
    lane_id: str
    orders_processed: int = 0
    avg_throughput_per_hour: float = 0.0
    peak_hour_throughput: float = 0.0
    utilization_rate: float = 0.0
    error_rate: float = 0.0

@dataclass
class AlertThreshold:
    """Monitoring alert threshold"""
    metric_name: str
    operator: str  # "gt", "lt", "eq"
    threshold_value: float
    severity: str  # "warning", "critical"
    enabled: bool = True

# ================================
# REAL-TIME MONITORING
# ================================

class RealTimeMonitor:
    """Real-time monitoring of drive-thru operations"""
    
    def __init__(self, window_minutes: int = 15):
        self.window_minutes = window_minutes
        self.active_orders: Dict[str, OrderMetrics] = {}
        self.completed_orders: deque = deque(maxlen=1000)  # Last 1000 orders
        
        # Real-time metrics (sliding window)
        self.order_times = deque(maxlen=100)
        self.confidence_scores = deque(maxlen=500)
        self.latency_measurements = deque(maxlen=500)
        
        # Lane-specific tracking
        self.lane_metrics: Dict[str, LaneMetrics] = {}
        
        # Alert thresholds
        self.alert_thresholds = self._init_default_thresholds()
        self.active_alerts: List[Dict[str, Any]] = []
        
        # Event callbacks
        self.alert_callback: Optional[callable] = None
        self.metrics_callback: Optional[callable] = None
    
    def _init_default_thresholds(self) -> List[AlertThreshold]:
        """Initialize default monitoring thresholds"""
        return [
            AlertThreshold("avg_order_time", "gt", 180.0, "warning"),  # >3 minutes
            AlertThreshold("avg_order_time", "gt", 300.0, "critical"),  # >5 minutes
            AlertThreshold("completion_rate", "lt", 0.85, "warning"),  # <85%
            AlertThreshold("completion_rate", "lt", 0.70, "critical"),  # <70%
            AlertThreshold("avg_speech_confidence", "lt", 0.70, "warning"),  # <70%
            AlertThreshold("avg_latency_ms", "gt", 500.0, "warning"),  # >500ms
            AlertThreshold("avg_latency_ms", "gt", 1000.0, "critical"),  # >1s
            AlertThreshold("staff_escalation_rate", "gt", 0.15, "warning"),  # >15%
        ]
    
    def start_order_tracking(self, session_id: str, lane_id: str) -> OrderMetrics:
        """Start tracking a new order"""
        metrics = OrderMetrics(
            session_id=session_id,
            lane_id=lane_id,
            start_time=datetime.now()
        )
        
        self.active_orders[session_id] = metrics
        
        # Initialize lane metrics if needed
        if lane_id not in self.lane_metrics:
            self.lane_metrics[lane_id] = LaneMetrics(lane_id=lane_id)
        
        return metrics
    
    def update_order_metrics(self, session_id: str, **kwargs):
        """Update metrics for an active order"""
        if session_id not in self.active_orders:
            return
        
        metrics = self.active_orders[session_id]
        
        for key, value in kwargs.items():
            if hasattr(metrics, key):
                if key == 'speech_recognition_confidence' and isinstance(value, (int, float)):
                    metrics.speech_recognition_confidence.append(value)
                    self.confidence_scores.append(value)
                elif key == 'latency_samples' and isinstance(value, (int, float)):
                    metrics.latency_samples.append(value)
                    self.latency_measurements.append(value)
                else:
                    setattr(metrics, key, value)
    
    def complete_order(self, session_id: str, success: bool = True, 
                      abandonment_reason: str = None) -> Optional[OrderMetrics]:
        """Complete order tracking"""
        if session_id not in self.active_orders:
            return None
        
        metrics = self.active_orders[session_id]
        metrics.end_time = datetime.now()
        metrics.completed_successfully = success
        metrics.abandonment_reason = abandonment_reason
        
        # Calculate total order time
        if metrics.end_time and metrics.start_time:
            metrics.total_order_time = (metrics.end_time - metrics.start_time).total_seconds()
            self.order_times.append(metrics.total_order_time)
        
        # Update lane metrics
        lane_metrics = self.lane_metrics[metrics.lane_id]
        lane_metrics.orders_processed += 1
        
        # Move to completed orders
        self.completed_orders.append(metrics)
        del self.active_orders[session_id]
        
        # Check for alerts
        self._check_alerts()
        
        return metrics
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current real-time metrics"""
        now = datetime.now()
        window_start = now - timedelta(minutes=self.window_minutes)
        
        # Filter recent orders
        recent_orders = [
            order for order in self.completed_orders
            if order.end_time and order.end_time >= window_start
        ]
        
        if not recent_orders:
            return self._empty_metrics()
        
        # Calculate metrics
        completed_count = len([o for o in recent_orders if o.completed_successfully])
        total_count = len(recent_orders)
        
        order_times = [o.total_order_time for o in recent_orders if o.total_order_time]
        
        metrics = {
            "timestamp": now.isoformat(),
            "window_minutes": self.window_minutes,
            "active_orders": len(self.active_orders),
            "orders_in_window": total_count,
            "completion_rate": completed_count / total_count if total_count > 0 else 0,
            
            # Timing metrics
            "avg_order_time": statistics.mean(order_times) if order_times else 0,
            "median_order_time": statistics.median(order_times) if order_times else 0,
            "max_order_time": max(order_times) if order_times else 0,
            
            # Quality metrics
            "avg_confidence": statistics.mean(list(self.confidence_scores)) if self.confidence_scores else 0,
            "avg_latency_ms": statistics.mean(list(self.latency_measurements)) if self.latency_measurements else 0,
            
            # Business metrics
            "total_revenue": sum(o.total_amount for o in recent_orders),
            "avg_order_value": statistics.mean([o.total_amount for o in recent_orders]) if recent_orders else 0,
            "upsell_conversion": len([o for o in recent_orders if o.upsell_accepted]) / len([o for o in recent_orders if o.upsell_offered]) if any(o.upsell_offered for o in recent_orders) else 0,
            
            # Lane breakdown
            "lane_metrics": {
                lane_id: {
                    "active_orders": len([o for o in self.active_orders.values() if o.lane_id == lane_id]),
                    "orders_processed": lane.orders_processed,
                    "throughput_per_hour": lane.avg_throughput_per_hour
                }
                for lane_id, lane in self.lane_metrics.items()
            },
            
            # Alerts
            "active_alerts": len(self.active_alerts),
            "alert_details": self.active_alerts
        }
        
        return metrics
    
    def _empty_metrics(self) -> Dict[str, Any]:
        """Return empty metrics when no data available"""
        return {
            "timestamp": datetime.now().isoformat(),
            "window_minutes": self.window_minutes,
            "active_orders": len(self.active_orders),
            "orders_in_window": 0,
            "completion_rate": 0,
            "avg_order_time": 0,
            "median_order_time": 0,
            "max_order_time": 0,
            "avg_confidence": 0,
            "avg_latency_ms": 0,
            "total_revenue": 0,
            "avg_order_value": 0,
            "upsell_conversion": 0,
            "lane_metrics": {},
            "active_alerts": 0,
            "alert_details": []
        }
    
    def _check_alerts(self):
        """Check current metrics against alert thresholds"""
        current_metrics = self.get_current_metrics()
        new_alerts = []
        
        for threshold in self.alert_thresholds:
            if not threshold.enabled:
                continue
            
            metric_value = current_metrics.get(threshold.metric_name)
            if metric_value is None:
                continue
            
            triggered = False
            if threshold.operator == "gt" and metric_value > threshold.threshold_value:
                triggered = True
            elif threshold.operator == "lt" and metric_value < threshold.threshold_value:
                triggered = True
            elif threshold.operator == "eq" and metric_value == threshold.threshold_value:
                triggered = True
            
            if triggered:
                alert = {
                    "id": str(uuid.uuid4()),
                    "metric": threshold.metric_name,
                    "current_value": metric_value,
                    "threshold": threshold.threshold_value,
                    "severity": threshold.severity,
                    "message": f"{threshold.metric_name} is {metric_value:.2f} (threshold: {threshold.threshold_value})",
                    "timestamp": datetime.now().isoformat()
                }
                new_alerts.append(alert)
        
        # Update active alerts (keep only recent ones)
        now = datetime.now()
        self.active_alerts = [
            alert for alert in self.active_alerts
            if datetime.fromisoformat(alert["timestamp"]) > now - timedelta(minutes=30)
        ]
        
        self.active_alerts.extend(new_alerts)
        
        # Notify callback
        if new_alerts and self.alert_callback:
            for alert in new_alerts:
                self.alert_callback(alert)

# ================================
# ANALYTICS ENGINE
# ================================

class RestaurantAnalytics:
    """Advanced analytics for restaurant operations"""
    
    def __init__(self):
        self.historical_data: List[OrderMetrics] = []
        
    def add_order_data(self, order_metrics: OrderMetrics):
        """Add order data to historical analysis"""
        self.historical_data.append(order_metrics)
    
    def generate_daily_report(self, date: datetime) -> Dict[str, Any]:
        """Generate comprehensive daily operations report"""
        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)
        
        daily_orders = [
            order for order in self.historical_data
            if start_of_day <= order.start_time < end_of_day
        ]
        
        if not daily_orders:
            return {"date": date.isoformat(), "no_data": True}
        
        completed_orders = [o for o in daily_orders if o.completed_successfully]
        
        # Peak hours analysis
        hourly_counts = defaultdict(int)
        for order in daily_orders:
            hour = order.start_time.hour
            hourly_counts[hour] += 1
        
        peak_hour = max(hourly_counts.items(), key=lambda x: x[1]) if hourly_counts else (0, 0)
        
        # Calculate comprehensive metrics
        order_times = [o.total_order_time for o in completed_orders if o.total_order_time]
        
        report = {
            "date": date.isoformat(),
            "summary": {
                "total_orders": len(daily_orders),
                "completed_orders": len(completed_orders),
                "completion_rate": len(completed_orders) / len(daily_orders) if daily_orders else 0,
                "total_revenue": sum(o.total_amount for o in completed_orders),
                "avg_order_value": statistics.mean([o.total_amount for o in completed_orders]) if completed_orders else 0
            },
            "timing_analysis": {
                "avg_order_time": statistics.mean(order_times) if order_times else 0,
                "median_order_time": statistics.median(order_times) if order_times else 0,
                "p95_order_time": self._percentile(order_times, 95) if order_times else 0,
                "fastest_order": min(order_times) if order_times else 0,
                "slowest_order": max(order_times) if order_times else 0
            },
            "quality_metrics": {
                "avg_clarifications": statistics.mean([o.clarification_attempts for o in daily_orders]),
                "staff_interventions": sum(o.staff_interventions for o in daily_orders),
                "avg_confidence": statistics.mean([o.average_confidence for o in daily_orders if o.average_confidence > 0]),
                "avg_audio_quality": statistics.mean([o.audio_quality_score for o in daily_orders if o.audio_quality_score])
            },
            "business_insights": {
                "upsell_offers": len([o for o in daily_orders if o.upsell_offered]),
                "upsell_conversions": len([o for o in daily_orders if o.upsell_accepted]),
                "upsell_conversion_rate": len([o for o in daily_orders if o.upsell_accepted]) / len([o for o in daily_orders if o.upsell_offered]) if any(o.upsell_offered for o in daily_orders) else 0,
                "combo_sales": len([o for o in daily_orders if o.combo_purchased]),
                "avg_items_per_order": statistics.mean([o.item_count for o in daily_orders])
            },
            "peak_hours": {
                "busiest_hour": peak_hour[0],
                "max_orders_per_hour": peak_hour[1],
                "hourly_breakdown": dict(hourly_counts)
            },
            "lane_performance": self._analyze_lane_performance(daily_orders)
        }
        
        return report
    
    def generate_trends_analysis(self, days: int = 30) -> Dict[str, Any]:
        """Generate trends analysis over specified period"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        period_orders = [
            order for order in self.historical_data
            if start_date <= order.start_time <= end_date
        ]
        
        # Group by day
        daily_metrics = defaultdict(list)
        for order in period_orders:
            day_key = order.start_time.date()
            daily_metrics[day_key].append(order)
        
        # Calculate daily aggregates
        daily_summaries = []
        for date, orders in daily_metrics.items():
            completed = [o for o in orders if o.completed_successfully]
            daily_summaries.append({
                "date": date.isoformat(),
                "total_orders": len(orders),
                "completion_rate": len(completed) / len(orders) if orders else 0,
                "revenue": sum(o.total_amount for o in completed),
                "avg_order_time": statistics.mean([o.total_order_time for o in completed if o.total_order_time]) if completed else 0
            })
        
        # Calculate trends
        completion_rates = [d["completion_rate"] for d in daily_summaries]
        revenues = [d["revenue"] for d in daily_summaries]
        order_times = [d["avg_order_time"] for d in daily_summaries if d["avg_order_time"] > 0]
        
        return {
            "period": {"start": start_date.isoformat(), "end": end_date.isoformat(), "days": days},
            "trends": {
                "completion_rate": {
                    "avg": statistics.mean(completion_rates) if completion_rates else 0,
                    "trend": self._calculate_trend(completion_rates),
                    "daily_values": completion_rates
                },
                "revenue": {
                    "total": sum(revenues),
                    "avg_daily": statistics.mean(revenues) if revenues else 0,
                    "trend": self._calculate_trend(revenues),
                    "daily_values": revenues
                },
                "order_time": {
                    "avg": statistics.mean(order_times) if order_times else 0,
                    "trend": self._calculate_trend(order_times),
                    "daily_values": order_times
                }
            },
            "daily_summaries": daily_summaries
        }
    
    def _analyze_lane_performance(self, orders: List[OrderMetrics]) -> Dict[str, Any]:
        """Analyze performance by lane"""
        lane_data = defaultdict(list)
        for order in orders:
            lane_data[order.lane_id].append(order)
        
        lane_analysis = {}
        for lane_id, lane_orders in lane_data.items():
            completed = [o for o in lane_orders if o.completed_successfully]
            order_times = [o.total_order_time for o in completed if o.total_order_time]
            
            lane_analysis[lane_id] = {
                "total_orders": len(lane_orders),
                "completion_rate": len(completed) / len(lane_orders) if lane_orders else 0,
                "avg_order_time": statistics.mean(order_times) if order_times else 0,
                "throughput": len(completed),
                "revenue": sum(o.total_amount for o in completed)
            }
        
        return lane_analysis
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile of data"""
        if not data:
            return 0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]
    
    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction from values"""
        if len(values) < 2:
            return "stable"
        
        # Simple trend calculation
        first_half = values[:len(values)//2]
        second_half = values[len(values)//2:]
        
        if not first_half or not second_half:
            return "stable"
        
        first_avg = statistics.mean(first_half)
        second_avg = statistics.mean(second_half)
        
        change_percent = ((second_avg - first_avg) / first_avg * 100) if first_avg != 0 else 0
        
        if change_percent > 5:
            return "increasing"
        elif change_percent < -5:
            return "decreasing"
        else:
            return "stable"

# ================================
# MONITORING DASHBOARD DATA
# ================================

class MonitoringDashboard:
    """Data provider for monitoring dashboard"""
    
    def __init__(self, monitor: RealTimeMonitor, analytics: RestaurantAnalytics):
        self.monitor = monitor
        self.analytics = analytics
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get complete dashboard data"""
        current_metrics = self.monitor.get_current_metrics()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "realtime": current_metrics,
            "alerts": {
                "active_count": len(self.monitor.active_alerts),
                "critical_count": len([a for a in self.monitor.active_alerts if a["severity"] == "critical"]),
                "alerts": self.monitor.active_alerts
            },
            "lanes": current_metrics.get("lane_metrics", {}),
            "trends": self._get_short_term_trends()
        }
    
    def _get_short_term_trends(self) -> Dict[str, Any]:
        """Get short-term trends for dashboard"""
        # Last 4 hours of data in 15-minute buckets
        now = datetime.now()
        buckets = []
        
        for i in range(16):  # 16 * 15 minutes = 4 hours
            bucket_end = now - timedelta(minutes=i * 15)
            bucket_start = bucket_end - timedelta(minutes=15)
            
            bucket_orders = [
                order for order in self.monitor.completed_orders
                if order.end_time and bucket_start <= order.end_time < bucket_end
            ]
            
            completed = [o for o in bucket_orders if o.completed_successfully]
            
            buckets.append({
                "time": bucket_start.strftime("%H:%M"),
                "orders": len(bucket_orders),
                "completion_rate": len(completed) / len(bucket_orders) if bucket_orders else 0,
                "revenue": sum(o.total_amount for o in completed)
            })
        
        return {
            "last_4_hours": list(reversed(buckets)),
            "current_hour_projection": self._project_current_hour()
        }
    
    def _project_current_hour(self) -> Dict[str, Any]:
        """Project metrics for current hour"""
        now = datetime.now()
        hour_start = now.replace(minute=0, second=0, microsecond=0)
        
        hour_orders = [
            order for order in self.monitor.completed_orders
            if order.end_time and order.end_time >= hour_start
        ]
        
        if not hour_orders:
            return {"orders": 0, "projected_orders": 0, "revenue": 0, "projected_revenue": 0}
        
        # Calculate projection based on elapsed time
        elapsed_minutes = (now - hour_start).total_seconds() / 60
        completion_rate = elapsed_minutes / 60  # Fraction of hour completed
        
        current_orders = len(hour_orders)
        current_revenue = sum(o.total_amount for o in hour_orders if o.completed_successfully)
        
        projected_orders = int(current_orders / completion_rate) if completion_rate > 0 else 0
        projected_revenue = current_revenue / completion_rate if completion_rate > 0 else 0
        
        return {
            "orders": current_orders,
            "projected_orders": projected_orders,
            "revenue": current_revenue,
            "projected_revenue": projected_revenue
        }

# ================================
# TESTING
# ================================

async def test_monitoring():
    """Test monitoring system"""
    print("=== Restaurant Monitoring Test ===")
    
    # Create monitoring system
    monitor = RealTimeMonitor(window_minutes=5)
    analytics = RestaurantAnalytics()
    dashboard = MonitoringDashboard(monitor, analytics)
    
    # Simulate some orders
    for i in range(5):
        session_id = f"test_order_{i}"
        
        # Start tracking
        metrics = monitor.start_order_tracking(session_id, "lane_1")
        
        # Update some metrics
        monitor.update_order_metrics(session_id,
                                   item_count=2,
                                   total_amount=12.50,
                                   speech_recognition_confidence=0.85,
                                   latency_samples=250.0)
        
        # Complete order
        await asyncio.sleep(0.1)  # Simulate processing time
        completed_metrics = monitor.complete_order(session_id, success=True)
        
        if completed_metrics:
            analytics.add_order_data(completed_metrics)
    
    # Get dashboard data
    dashboard_data = dashboard.get_dashboard_data()
    print(f"Dashboard data: {json.dumps(dashboard_data, indent=2, default=str)}")
    
    # Generate daily report
    daily_report = analytics.generate_daily_report(datetime.now())
    print(f"Daily report: {json.dumps(daily_report, indent=2, default=str)}")

if __name__ == "__main__":
    asyncio.run(test_monitoring())