"""
Performance Benchmarking System
Comprehensive KPI tracking, competitive analysis, and automated reporting for restaurant voice ordering system.
Provides enterprise-grade performance monitoring and benchmarking across multiple locations.
"""

import asyncio
import json
import sqlite3
import statistics
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import aiohttp
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class KPICategory(Enum):
    """KPI categories for organized tracking"""
    OPERATIONAL = "operational"
    CUSTOMER_EXPERIENCE = "customer_experience"
    FINANCIAL = "financial"
    TECHNICAL = "technical"
    STAFF_PERFORMANCE = "staff_performance"

class BenchmarkPeriod(Enum):
    """Time periods for benchmarking"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"

class CompetitorType(Enum):
    """Types of competitive benchmarks"""
    DIRECT_COMPETITOR = "direct_competitor"
    INDUSTRY_AVERAGE = "industry_average"
    BEST_IN_CLASS = "best_in_class"
    INTERNAL_BASELINE = "internal_baseline"

@dataclass
class KPIMetric:
    """Individual KPI metric definition"""
    id: str
    name: str
    description: str
    category: KPICategory
    unit: str
    target_value: float
    warning_threshold: float
    critical_threshold: float
    calculation_method: str
    data_sources: List[str]
    frequency: str
    owner: str
    created_at: datetime
    is_active: bool = True

@dataclass
class KPIValue:
    """Recorded KPI value"""
    kpi_id: str
    location_id: str
    value: float
    timestamp: datetime
    period: BenchmarkPeriod
    context: Dict[str, Any]
    confidence_score: float = 1.0
    data_quality_score: float = 1.0

@dataclass
class CompetitiveBenchmark:
    """Competitive benchmark data"""
    id: str
    kpi_id: str
    competitor_name: str
    competitor_type: CompetitorType
    benchmark_value: float
    source: str
    collection_date: datetime
    reliability_score: float
    geographic_scope: str
    market_segment: str
    notes: str

@dataclass
class PerformanceReport:
    """Performance report structure"""
    id: str
    title: str
    location_ids: List[str]
    report_period: BenchmarkPeriod
    start_date: datetime
    end_date: datetime
    kpi_summaries: Dict[str, Any]
    competitive_analysis: Dict[str, Any]
    recommendations: List[str]
    executive_summary: str
    generated_at: datetime
    report_type: str

class KPICalculator:
    """Handles KPI calculations and data aggregation"""
    
    def __init__(self):
        self.calculation_methods = {
            "average": self._calculate_average,
            "sum": self._calculate_sum,
            "percentage": self._calculate_percentage,
            "ratio": self._calculate_ratio,
            "median": self._calculate_median,
            "growth_rate": self._calculate_growth_rate,
            "variance": self._calculate_variance,
            "trend": self._calculate_trend
        }
    
    async def calculate_kpi(self, kpi: KPIMetric, data: List[Dict], period: BenchmarkPeriod) -> KPIValue:
        """Calculate KPI value from raw data"""
        try:
            calculation_func = self.calculation_methods.get(kpi.calculation_method)
            if not calculation_func:
                raise ValueError(f"Unknown calculation method: {kpi.calculation_method}")
            
            value = await calculation_func(data, kpi)
            confidence_score = self._assess_data_confidence(data, kpi)
            quality_score = self._assess_data_quality(data)
            
            return KPIValue(
                kpi_id=kpi.id,
                location_id=data[0].get('location_id', 'unknown') if data else 'unknown',
                value=value,
                timestamp=datetime.now(),
                period=period,
                context={'data_points': len(data), 'calculation_method': kpi.calculation_method},
                confidence_score=confidence_score,
                data_quality_score=quality_score
            )
        except Exception as e:
            logger.error(f"Error calculating KPI {kpi.id}: {str(e)}")
            raise
    
    async def _calculate_average(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Calculate average value"""
        values = [item.get('value', 0) for item in data if item.get('value') is not None]
        return statistics.mean(values) if values else 0.0
    
    async def _calculate_sum(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Calculate sum of values"""
        return sum(item.get('value', 0) for item in data if item.get('value') is not None)
    
    async def _calculate_percentage(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Calculate percentage (numerator/denominator * 100)"""
        numerator = sum(item.get('numerator', 0) for item in data)
        denominator = sum(item.get('denominator', 0) for item in data)
        return (numerator / denominator * 100) if denominator > 0 else 0.0
    
    async def _calculate_ratio(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Calculate ratio"""
        numerator = sum(item.get('numerator', 0) for item in data)
        denominator = sum(item.get('denominator', 0) for item in data)
        return (numerator / denominator) if denominator > 0 else 0.0
    
    async def _calculate_median(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Calculate median value"""
        values = [item.get('value', 0) for item in data if item.get('value') is not None]
        return statistics.median(values) if values else 0.0
    
    async def _calculate_growth_rate(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Calculate growth rate between periods"""
        if len(data) < 2:
            return 0.0
        
        # Sort by timestamp
        sorted_data = sorted(data, key=lambda x: x.get('timestamp', datetime.min))
        current = sorted_data[-1].get('value', 0)
        previous = sorted_data[0].get('value', 0)
        
        return ((current - previous) / previous * 100) if previous > 0 else 0.0
    
    async def _calculate_variance(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Calculate variance"""
        values = [item.get('value', 0) for item in data if item.get('value') is not None]
        return statistics.variance(values) if len(values) > 1 else 0.0
    
    async def _calculate_trend(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Calculate trend direction (-1 to 1)"""
        if len(data) < 2:
            return 0.0
        
        values = [item.get('value', 0) for item in data]
        # Simple linear trend calculation
        n = len(values)
        x_mean = (n - 1) / 2
        y_mean = statistics.mean(values)
        
        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))
        
        slope = numerator / denominator if denominator > 0 else 0
        return max(-1, min(1, slope))  # Normalize to [-1, 1]
    
    def _assess_data_confidence(self, data: List[Dict], kpi: KPIMetric) -> float:
        """Assess confidence in the calculated value"""
        if not data:
            return 0.0
        
        # Base confidence on data completeness and consistency
        expected_data_points = self._get_expected_data_points(kpi.frequency)
        completeness = min(1.0, len(data) / expected_data_points)
        
        # Assess data consistency (lower variance = higher confidence)
        values = [item.get('value', 0) for item in data if item.get('value') is not None]
        if len(values) > 1:
            cv = statistics.stdev(values) / statistics.mean(values) if statistics.mean(values) > 0 else 1.0
            consistency = max(0.0, 1.0 - cv)
        else:
            consistency = 0.5
        
        return (completeness + consistency) / 2
    
    def _assess_data_quality(self, data: List[Dict]) -> float:
        """Assess overall data quality"""
        if not data:
            return 0.0
        
        # Check for missing values, outliers, and data freshness
        total_fields = 0
        missing_fields = 0
        
        for item in data:
            for key, value in item.items():
                total_fields += 1
                if value is None or value == "":
                    missing_fields += 1
        
        completeness = 1.0 - (missing_fields / total_fields) if total_fields > 0 else 0.0
        
        # Simple freshness check (data should be recent)
        latest_timestamp = max(
            item.get('timestamp', datetime.min) for item in data 
            if item.get('timestamp')
        )
        
        if isinstance(latest_timestamp, str):
            latest_timestamp = datetime.fromisoformat(latest_timestamp)
        
        age_days = (datetime.now() - latest_timestamp).days
        freshness = max(0.0, 1.0 - (age_days / 30))  # Degrade over 30 days
        
        return (completeness + freshness) / 2
    
    def _get_expected_data_points(self, frequency: str) -> int:
        """Get expected number of data points based on frequency"""
        frequency_map = {
            "hourly": 24,
            "daily": 7,
            "weekly": 4,
            "monthly": 12,
            "quarterly": 4,
            "yearly": 5
        }
        return frequency_map.get(frequency, 10)

class CompetitiveAnalyzer:
    """Handles competitive benchmarking and analysis"""
    
    def __init__(self):
        self.benchmark_sources = {
            "industry_reports": self._fetch_industry_reports,
            "market_research": self._fetch_market_research,
            "public_data": self._fetch_public_data,
            "survey_data": self._fetch_survey_data
        }
    
    async def analyze_competitive_position(
        self, 
        kpi_values: List[KPIValue], 
        benchmarks: List[CompetitiveBenchmark]
    ) -> Dict[str, Any]:
        """Analyze competitive position for given KPIs"""
        analysis = {
            "overall_score": 0.0,
            "kpi_analysis": {},
            "competitive_gaps": [],
            "strengths": [],
            "recommendations": []
        }
        
        total_score = 0.0
        analyzed_kpis = 0
        
        for kpi_value in kpi_values:
            kpi_benchmarks = [b for b in benchmarks if b.kpi_id == kpi_value.kpi_id]
            
            if kpi_benchmarks:
                kpi_analysis = await self._analyze_kpi_competitiveness(kpi_value, kpi_benchmarks)
                analysis["kpi_analysis"][kpi_value.kpi_id] = kpi_analysis
                total_score += kpi_analysis["competitive_score"]
                analyzed_kpis += 1
                
                # Identify gaps and strengths
                if kpi_analysis["competitive_score"] < 0.3:
                    analysis["competitive_gaps"].append({
                        "kpi_id": kpi_value.kpi_id,
                        "current_value": kpi_value.value,
                        "best_competitor": kpi_analysis["best_competitor"],
                        "gap_size": kpi_analysis["gap_to_best"]
                    })
                elif kpi_analysis["competitive_score"] > 0.8:
                    analysis["strengths"].append({
                        "kpi_id": kpi_value.kpi_id,
                        "current_value": kpi_value.value,
                        "competitive_advantage": kpi_analysis["advantage_over_average"]
                    })
        
        analysis["overall_score"] = total_score / analyzed_kpis if analyzed_kpis > 0 else 0.0
        analysis["recommendations"] = await self._generate_competitive_recommendations(analysis)
        
        return analysis
    
    async def _analyze_kpi_competitiveness(
        self, 
        kpi_value: KPIValue, 
        benchmarks: List[CompetitiveBenchmark]
    ) -> Dict[str, Any]:
        """Analyze single KPI against competitive benchmarks"""
        analysis = {
            "current_value": kpi_value.value,
            "competitive_score": 0.0,
            "percentile_rank": 0.0,
            "best_competitor": None,
            "worst_competitor": None,
            "industry_average": 0.0,
            "gap_to_best": 0.0,
            "advantage_over_average": 0.0
        }
        
        if not benchmarks:
            return analysis
        
        # Calculate statistics
        benchmark_values = [b.benchmark_value for b in benchmarks]
        analysis["industry_average"] = statistics.mean(benchmark_values)
        
        best_benchmark = max(benchmarks, key=lambda b: b.benchmark_value)
        worst_benchmark = min(benchmarks, key=lambda b: b.benchmark_value)
        
        analysis["best_competitor"] = {
            "name": best_benchmark.competitor_name,
            "value": best_benchmark.benchmark_value,
            "type": best_benchmark.competitor_type.value
        }
        
        analysis["worst_competitor"] = {
            "name": worst_benchmark.competitor_name,
            "value": worst_benchmark.benchmark_value,
            "type": worst_benchmark.competitor_type.value
        }
        
        # Calculate competitive position
        all_values = benchmark_values + [kpi_value.value]
        all_values.sort()
        position = all_values.index(kpi_value.value)
        analysis["percentile_rank"] = position / (len(all_values) - 1) if len(all_values) > 1 else 0.5
        
        # Competitive score (0-1, where 1 is best in class)
        if len(benchmark_values) > 0:
            min_val = min(benchmark_values)
            max_val = max(benchmark_values)
            if max_val > min_val:
                analysis["competitive_score"] = (kpi_value.value - min_val) / (max_val - min_val)
            else:
                analysis["competitive_score"] = 0.5
        
        # Calculate gaps and advantages
        analysis["gap_to_best"] = best_benchmark.benchmark_value - kpi_value.value
        analysis["advantage_over_average"] = kpi_value.value - analysis["industry_average"]
        
        return analysis
    
    async def _generate_competitive_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on competitive analysis"""
        recommendations = []
        
        # Address major gaps
        for gap in analysis["competitive_gaps"]:
            recommendations.append(
                f"Critical improvement needed for {gap['kpi_id']}: "
                f"Currently {gap['gap_size']:.1f} points behind best competitor "
                f"({gap['best_competitor']['name']})"
            )
        
        # Leverage strengths
        for strength in analysis["strengths"]:
            recommendations.append(
                f"Maintain competitive advantage in {strength['kpi_id']}: "
                f"Currently {strength['competitive_advantage']:.1f} points above industry average"
            )
        
        # Overall recommendations based on score
        if analysis["overall_score"] < 0.4:
            recommendations.append(
                "Overall competitive position needs significant improvement. "
                "Focus on top 3 performance gaps and implement aggressive improvement plan."
            )
        elif analysis["overall_score"] > 0.8:
            recommendations.append(
                "Strong competitive position. Focus on maintaining advantages "
                "and identifying new areas for differentiation."
            )
        
        return recommendations
    
    async def _fetch_industry_reports(self, kpi_id: str) -> List[CompetitiveBenchmark]:
        """Fetch benchmarks from industry reports"""
        # Simulated industry report data
        benchmarks = []
        
        # Example: Restaurant industry averages
        industry_data = {
            "order_accuracy": 92.5,
            "average_order_time": 180,
            "customer_satisfaction": 4.2,
            "order_volume_growth": 15.3,
            "cost_per_order": 2.45
        }
        
        if kpi_id in industry_data:
            benchmarks.append(CompetitiveBenchmark(
                id=f"industry_{kpi_id}",
                kpi_id=kpi_id,
                competitor_name="Industry Average",
                competitor_type=CompetitorType.INDUSTRY_AVERAGE,
                benchmark_value=industry_data[kpi_id],
                source="Restaurant Industry Report 2024",
                collection_date=datetime.now() - timedelta(days=30),
                reliability_score=0.8,
                geographic_scope="North America",
                market_segment="Quick Service Restaurant",
                notes="Based on 500+ restaurant survey"
            ))
        
        return benchmarks
    
    async def _fetch_market_research(self, kpi_id: str) -> List[CompetitiveBenchmark]:
        """Fetch benchmarks from market research"""
        # Simulated market research data
        return []
    
    async def _fetch_public_data(self, kpi_id: str) -> List[CompetitiveBenchmark]:
        """Fetch benchmarks from public data sources"""
        # Simulated public data
        return []
    
    async def _fetch_survey_data(self, kpi_id: str) -> List[CompetitiveBenchmark]:
        """Fetch benchmarks from survey data"""
        # Simulated survey data
        return []

class ReportGenerator:
    """Generates automated performance reports"""
    
    def __init__(self):
        self.report_templates = {
            "executive_summary": self._generate_executive_summary,
            "operational_dashboard": self._generate_operational_dashboard,
            "competitive_analysis": self._generate_competitive_analysis,
            "trend_analysis": self._generate_trend_analysis,
            "location_comparison": self._generate_location_comparison
        }
    
    async def generate_performance_report(
        self,
        kpi_values: List[KPIValue],
        competitive_analysis: Dict[str, Any],
        report_type: str = "executive_summary",
        period: BenchmarkPeriod = BenchmarkPeriod.MONTHLY
    ) -> PerformanceReport:
        """Generate comprehensive performance report"""
        
        report_id = f"perf_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Generate KPI summaries
        kpi_summaries = await self._summarize_kpis(kpi_values)
        
        # Generate report content
        generator = self.report_templates.get(report_type, self._generate_executive_summary)
        content = await generator(kpi_summaries, competitive_analysis, period)
        
        return PerformanceReport(
            id=report_id,
            title=content["title"],
            location_ids=list(set(kv.location_id for kv in kpi_values)),
            report_period=period,
            start_date=datetime.now() - timedelta(days=30),
            end_date=datetime.now(),
            kpi_summaries=kpi_summaries,
            competitive_analysis=competitive_analysis,
            recommendations=content["recommendations"],
            executive_summary=content["executive_summary"],
            generated_at=datetime.now(),
            report_type=report_type
        )
    
    async def _summarize_kpis(self, kpi_values: List[KPIValue]) -> Dict[str, Any]:
        """Summarize KPI performance"""
        summary = {
            "total_kpis": len(kpi_values),
            "kpi_categories": {},
            "performance_highlights": [],
            "areas_of_concern": []
        }
        
        # Group by category and analyze
        category_groups = {}
        for kv in kpi_values:
            category = kv.context.get('category', 'unknown')
            if category not in category_groups:
                category_groups[category] = []
            category_groups[category].append(kv)
        
        for category, values in category_groups.items():
            avg_confidence = statistics.mean(v.confidence_score for v in values)
            avg_quality = statistics.mean(v.data_quality_score for v in values)
            
            summary["kpi_categories"][category] = {
                "count": len(values),
                "avg_confidence": avg_confidence,
                "avg_quality": avg_quality,
                "values": [{"kpi_id": v.kpi_id, "value": v.value} for v in values]
            }
            
            # Identify highlights and concerns
            for value in values:
                if value.confidence_score > 0.8 and value.data_quality_score > 0.8:
                    summary["performance_highlights"].append({
                        "kpi_id": value.kpi_id,
                        "value": value.value,
                        "reason": "High confidence and quality data"
                    })
                elif value.confidence_score < 0.5 or value.data_quality_score < 0.5:
                    summary["areas_of_concern"].append({
                        "kpi_id": value.kpi_id,
                        "value": value.value,
                        "reason": "Low data confidence or quality"
                    })
        
        return summary
    
    async def _generate_executive_summary(
        self, 
        kpi_summaries: Dict[str, Any], 
        competitive_analysis: Dict[str, Any],
        period: BenchmarkPeriod
    ) -> Dict[str, Any]:
        """Generate executive summary report"""
        
        # Analyze overall performance
        overall_score = competitive_analysis.get("overall_score", 0.0)
        performance_rating = "Excellent" if overall_score > 0.8 else \
                           "Good" if overall_score > 0.6 else \
                           "Fair" if overall_score > 0.4 else "Needs Improvement"
        
        executive_summary = f"""
        Performance Summary ({period.value.title()} Report)
        
        Overall Performance Rating: {performance_rating} ({overall_score:.1%})
        
        Key Highlights:
        • Total KPIs Tracked: {kpi_summaries['total_kpis']}
        • Competitive Strengths: {len(competitive_analysis.get('strengths', []))}
        • Areas Needing Attention: {len(competitive_analysis.get('competitive_gaps', []))}
        
        Performance Insights:
        • {len(kpi_summaries.get('performance_highlights', []))} KPIs showing strong performance
        • {len(kpi_summaries.get('areas_of_concern', []))} areas require data quality improvement
        
        Strategic Focus Areas:
        {self._format_recommendations(competitive_analysis.get('recommendations', []))}
        """
        
        return {
            "title": f"Executive Performance Summary - {period.value.title()}",
            "executive_summary": executive_summary,
            "recommendations": competitive_analysis.get('recommendations', [])
        }
    
    async def _generate_operational_dashboard(
        self, 
        kpi_summaries: Dict[str, Any], 
        competitive_analysis: Dict[str, Any],
        period: BenchmarkPeriod
    ) -> Dict[str, Any]:
        """Generate operational dashboard report"""
        return {
            "title": f"Operational Dashboard - {period.value.title()}",
            "executive_summary": "Detailed operational metrics and trends",
            "recommendations": ["Monitor key operational KPIs", "Address performance gaps"]
        }
    
    async def _generate_competitive_analysis(
        self, 
        kpi_summaries: Dict[str, Any], 
        competitive_analysis: Dict[str, Any],
        period: BenchmarkPeriod
    ) -> Dict[str, Any]:
        """Generate competitive analysis report"""
        return {
            "title": f"Competitive Analysis - {period.value.title()}",
            "executive_summary": "Comprehensive competitive benchmarking analysis",
            "recommendations": competitive_analysis.get('recommendations', [])
        }
    
    async def _generate_trend_analysis(
        self, 
        kpi_summaries: Dict[str, Any], 
        competitive_analysis: Dict[str, Any],
        period: BenchmarkPeriod
    ) -> Dict[str, Any]:
        """Generate trend analysis report"""
        return {
            "title": f"Trend Analysis - {period.value.title()}",
            "executive_summary": "Historical trends and predictive insights",
            "recommendations": ["Continue positive trends", "Address declining metrics"]
        }
    
    async def _generate_location_comparison(
        self, 
        kpi_summaries: Dict[str, Any], 
        competitive_analysis: Dict[str, Any],
        period: BenchmarkPeriod
    ) -> Dict[str, Any]:
        """Generate location comparison report"""
        return {
            "title": f"Location Performance Comparison - {period.value.title()}",
            "executive_summary": "Cross-location performance analysis",
            "recommendations": ["Share best practices across locations", "Address underperforming sites"]
        }
    
    def _format_recommendations(self, recommendations: List[str]) -> str:
        """Format recommendations for display"""
        if not recommendations:
            return "• No specific recommendations at this time"
        
        return "\n".join(f"• {rec}" for rec in recommendations[:5])  # Top 5 recommendations

class PerformanceBenchmarkingSystem:
    """Main performance benchmarking system coordinator"""
    
    def __init__(self, db_path: str = "performance_benchmarking.db"):
        self.db_path = db_path
        self.kpi_calculator = KPICalculator()
        self.competitive_analyzer = CompetitiveAnalyzer()
        self.report_generator = ReportGenerator()
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS kpi_metrics (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    category TEXT,
                    unit TEXT,
                    target_value REAL,
                    warning_threshold REAL,
                    critical_threshold REAL,
                    calculation_method TEXT,
                    data_sources TEXT,
                    frequency TEXT,
                    owner TEXT,
                    created_at TEXT,
                    is_active BOOLEAN DEFAULT 1
                );
                
                CREATE TABLE IF NOT EXISTS kpi_values (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kpi_id TEXT,
                    location_id TEXT,
                    value REAL,
                    timestamp TEXT,
                    period TEXT,
                    context TEXT,
                    confidence_score REAL,
                    data_quality_score REAL,
                    FOREIGN KEY (kpi_id) REFERENCES kpi_metrics (id)
                );
                
                CREATE TABLE IF NOT EXISTS competitive_benchmarks (
                    id TEXT PRIMARY KEY,
                    kpi_id TEXT,
                    competitor_name TEXT,
                    competitor_type TEXT,
                    benchmark_value REAL,
                    source TEXT,
                    collection_date TEXT,
                    reliability_score REAL,
                    geographic_scope TEXT,
                    market_segment TEXT,
                    notes TEXT,
                    FOREIGN KEY (kpi_id) REFERENCES kpi_metrics (id)
                );
                
                CREATE TABLE IF NOT EXISTS performance_reports (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    location_ids TEXT,
                    report_period TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    kpi_summaries TEXT,
                    competitive_analysis TEXT,
                    recommendations TEXT,
                    executive_summary TEXT,
                    generated_at TEXT,
                    report_type TEXT
                );
                
                CREATE INDEX IF NOT EXISTS idx_kpi_values_kpi_id ON kpi_values(kpi_id);
                CREATE INDEX IF NOT EXISTS idx_kpi_values_location ON kpi_values(location_id);
                CREATE INDEX IF NOT EXISTS idx_kpi_values_timestamp ON kpi_values(timestamp);
                CREATE INDEX IF NOT EXISTS idx_benchmarks_kpi_id ON competitive_benchmarks(kpi_id);
            """)
    
    async def add_kpi_metric(self, kpi: KPIMetric) -> bool:
        """Add new KPI metric definition"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO kpi_metrics 
                    (id, name, description, category, unit, target_value, warning_threshold, 
                     critical_threshold, calculation_method, data_sources, frequency, owner, 
                     created_at, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    kpi.id, kpi.name, kpi.description, kpi.category.value, kpi.unit,
                    kpi.target_value, kpi.warning_threshold, kpi.critical_threshold,
                    kpi.calculation_method, json.dumps(kpi.data_sources), kpi.frequency,
                    kpi.owner, kpi.created_at.isoformat(), kpi.is_active
                ))
            logger.info(f"Added KPI metric: {kpi.name}")
            return True
        except Exception as e:
            logger.error(f"Error adding KPI metric: {str(e)}")
            return False
    
    async def record_kpi_value(self, kpi_value: KPIValue) -> bool:
        """Record KPI value"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO kpi_values 
                    (kpi_id, location_id, value, timestamp, period, context, 
                     confidence_score, data_quality_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    kpi_value.kpi_id, kpi_value.location_id, kpi_value.value,
                    kpi_value.timestamp.isoformat(), kpi_value.period.value,
                    json.dumps(kpi_value.context), kpi_value.confidence_score,
                    kpi_value.data_quality_score
                ))
            return True
        except Exception as e:
            logger.error(f"Error recording KPI value: {str(e)}")
            return False
    
    async def add_competitive_benchmark(self, benchmark: CompetitiveBenchmark) -> bool:
        """Add competitive benchmark"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO competitive_benchmarks 
                    (id, kpi_id, competitor_name, competitor_type, benchmark_value, 
                     source, collection_date, reliability_score, geographic_scope, 
                     market_segment, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    benchmark.id, benchmark.kpi_id, benchmark.competitor_name,
                    benchmark.competitor_type.value, benchmark.benchmark_value,
                    benchmark.source, benchmark.collection_date.isoformat(),
                    benchmark.reliability_score, benchmark.geographic_scope,
                    benchmark.market_segment, benchmark.notes
                ))
            return True
        except Exception as e:
            logger.error(f"Error adding competitive benchmark: {str(e)}")
            return False
    
    async def get_kpi_metrics(self, category: Optional[KPICategory] = None) -> List[KPIMetric]:
        """Get KPI metrics, optionally filtered by category"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if category:
                    cursor = conn.execute(
                        "SELECT * FROM kpi_metrics WHERE category = ? AND is_active = 1",
                        (category.value,)
                    )
                else:
                    cursor = conn.execute("SELECT * FROM kpi_metrics WHERE is_active = 1")
                
                metrics = []
                for row in cursor.fetchall():
                    metrics.append(KPIMetric(
                        id=row[0],
                        name=row[1],
                        description=row[2],
                        category=KPICategory(row[3]),
                        unit=row[4],
                        target_value=row[5],
                        warning_threshold=row[6],
                        critical_threshold=row[7],
                        calculation_method=row[8],
                        data_sources=json.loads(row[9]) if row[9] else [],
                        frequency=row[10],
                        owner=row[11],
                        created_at=datetime.fromisoformat(row[12]),
                        is_active=bool(row[13])
                    ))
                
                return metrics
        except Exception as e:
            logger.error(f"Error getting KPI metrics: {str(e)}")
            return []
    
    async def get_kpi_values(
        self, 
        kpi_id: Optional[str] = None,
        location_id: Optional[str] = None,
        period: Optional[BenchmarkPeriod] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[KPIValue]:
        """Get KPI values with optional filters"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = "SELECT * FROM kpi_values WHERE 1=1"
                params = []
                
                if kpi_id:
                    query += " AND kpi_id = ?"
                    params.append(kpi_id)
                
                if location_id:
                    query += " AND location_id = ?"
                    params.append(location_id)
                
                if period:
                    query += " AND period = ?"
                    params.append(period.value)
                
                if start_date:
                    query += " AND timestamp >= ?"
                    params.append(start_date.isoformat())
                
                if end_date:
                    query += " AND timestamp <= ?"
                    params.append(end_date.isoformat())
                
                query += " ORDER BY timestamp DESC"
                
                cursor = conn.execute(query, params)
                values = []
                
                for row in cursor.fetchall():
                    values.append(KPIValue(
                        kpi_id=row[1],
                        location_id=row[2],
                        value=row[3],
                        timestamp=datetime.fromisoformat(row[4]),
                        period=BenchmarkPeriod(row[5]),
                        context=json.loads(row[6]) if row[6] else {},
                        confidence_score=row[7],
                        data_quality_score=row[8]
                    ))
                
                return values
        except Exception as e:
            logger.error(f"Error getting KPI values: {str(e)}")
            return []
    
    async def get_competitive_benchmarks(self, kpi_id: Optional[str] = None) -> List[CompetitiveBenchmark]:
        """Get competitive benchmarks"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if kpi_id:
                    cursor = conn.execute(
                        "SELECT * FROM competitive_benchmarks WHERE kpi_id = ?",
                        (kpi_id,)
                    )
                else:
                    cursor = conn.execute("SELECT * FROM competitive_benchmarks")
                
                benchmarks = []
                for row in cursor.fetchall():
                    benchmarks.append(CompetitiveBenchmark(
                        id=row[0],
                        kpi_id=row[1],
                        competitor_name=row[2],
                        competitor_type=CompetitorType(row[3]),
                        benchmark_value=row[4],
                        source=row[5],
                        collection_date=datetime.fromisoformat(row[6]),
                        reliability_score=row[7],
                        geographic_scope=row[8],
                        market_segment=row[9],
                        notes=row[10]
                    ))
                
                return benchmarks
        except Exception as e:
            logger.error(f"Error getting competitive benchmarks: {str(e)}")
            return []
    
    async def generate_comprehensive_report(
        self,
        location_ids: List[str],
        period: BenchmarkPeriod = BenchmarkPeriod.MONTHLY,
        report_type: str = "executive_summary"
    ) -> Optional[PerformanceReport]:
        """Generate comprehensive performance report"""
        try:
            # Get recent KPI values for specified locations
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)  # Last 30 days
            
            kpi_values = []
            for location_id in location_ids:
                location_values = await self.get_kpi_values(
                    location_id=location_id,
                    start_date=start_date,
                    end_date=end_date
                )
                kpi_values.extend(location_values)
            
            if not kpi_values:
                logger.warning("No KPI values found for report generation")
                return None
            
            # Get competitive benchmarks
            all_benchmarks = await self.get_competitive_benchmarks()
            
            # Perform competitive analysis
            competitive_analysis = await self.competitive_analyzer.analyze_competitive_position(
                kpi_values, all_benchmarks
            )
            
            # Generate report
            report = await self.report_generator.generate_performance_report(
                kpi_values, competitive_analysis, report_type, period
            )
            
            # Save report to database
            await self.save_report(report)
            
            logger.info(f"Generated performance report: {report.id}")
            return report
            
        except Exception as e:
            logger.error(f"Error generating comprehensive report: {str(e)}")
            return None
    
    async def save_report(self, report: PerformanceReport) -> bool:
        """Save performance report to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO performance_reports 
                    (id, title, location_ids, report_period, start_date, end_date,
                     kpi_summaries, competitive_analysis, recommendations,
                     executive_summary, generated_at, report_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    report.id, report.title, json.dumps(report.location_ids),
                    report.report_period.value, report.start_date.isoformat(),
                    report.end_date.isoformat(), json.dumps(report.kpi_summaries),
                    json.dumps(report.competitive_analysis), json.dumps(report.recommendations),
                    report.executive_summary, report.generated_at.isoformat(),
                    report.report_type
                ))
            return True
        except Exception as e:
            logger.error(f"Error saving report: {str(e)}")
            return False
    
    async def run_automated_benchmarking(self) -> Dict[str, Any]:
        """Run automated benchmarking process"""
        try:
            logger.info("Starting automated benchmarking process...")
            
            # Get all active KPIs
            kpi_metrics = await self.get_kpi_metrics()
            
            # Simulate data collection and KPI calculation
            results = {
                "processed_kpis": 0,
                "new_benchmarks": 0,
                "reports_generated": 0,
                "errors": []
            }
            
            for kpi in kpi_metrics:
                try:
                    # Simulate data collection
                    sample_data = await self._generate_sample_data(kpi)
                    
                    # Calculate KPI value
                    kpi_value = await self.kpi_calculator.calculate_kpi(
                        kpi, sample_data, BenchmarkPeriod.DAILY
                    )
                    
                    # Record the value
                    await self.record_kpi_value(kpi_value)
                    results["processed_kpis"] += 1
                    
                    # Fetch competitive benchmarks
                    benchmarks = await self.competitive_analyzer._fetch_industry_reports(kpi.id)
                    for benchmark in benchmarks:
                        await self.add_competitive_benchmark(benchmark)
                        results["new_benchmarks"] += 1
                    
                except Exception as e:
                    results["errors"].append(f"Error processing KPI {kpi.id}: {str(e)}")
            
            logger.info(f"Automated benchmarking completed: {results}")
            return results
            
        except Exception as e:
            logger.error(f"Error in automated benchmarking: {str(e)}")
            return {"error": str(e)}
    
    async def _generate_sample_data(self, kpi: KPIMetric) -> List[Dict]:
        """Generate sample data for KPI calculation"""
        # Simulate realistic data based on KPI type
        import random
        
        base_values = {
            "order_accuracy": 90 + random.uniform(-5, 8),
            "average_order_time": 150 + random.uniform(-30, 60),
            "customer_satisfaction": 4.0 + random.uniform(-0.5, 1.0),
            "order_volume": random.randint(100, 500),
            "cost_per_order": 2.0 + random.uniform(-0.5, 1.0)
        }
        
        sample_data = []
        for i in range(10):  # 10 data points
            data_point = {
                'value': base_values.get(kpi.id, random.uniform(50, 100)),
                'timestamp': datetime.now() - timedelta(hours=i),
                'location_id': f"location_{random.randint(1, 5)}"
            }
            
            # Add specific fields based on calculation method
            if kpi.calculation_method == "percentage":
                data_point['numerator'] = random.randint(80, 100)
                data_point['denominator'] = 100
            elif kpi.calculation_method == "ratio":
                data_point['numerator'] = random.uniform(1.0, 3.0)
                data_point['denominator'] = 1.0
            
            sample_data.append(data_point)
        
        return sample_data

# Demo and Testing Functions
async def demo_performance_benchmarking():
    """Demonstrate the performance benchmarking system"""
    print("🏆 Performance Benchmarking System Demo")
    print("=" * 50)
    
    # Initialize system
    system = PerformanceBenchmarkingSystem("demo_performance.db")
    
    # 1. Add sample KPI metrics
    print("\n1. Adding Sample KPI Metrics...")
    
    sample_kpis = [
        KPIMetric(
            id="order_accuracy",
            name="Order Accuracy Rate",
            description="Percentage of orders completed without errors",
            category=KPICategory.OPERATIONAL,
            unit="percentage",
            target_value=95.0,
            warning_threshold=90.0,
            critical_threshold=85.0,
            calculation_method="percentage",
            data_sources=["order_system", "quality_control"],
            frequency="daily",
            owner="Operations Manager",
            created_at=datetime.now()
        ),
        KPIMetric(
            id="average_order_time",
            name="Average Order Time",
            description="Average time from order placement to completion",
            category=KPICategory.OPERATIONAL,
            unit="seconds",
            target_value=120.0,
            warning_threshold=180.0,
            critical_threshold=240.0,
            calculation_method="average",
            data_sources=["order_system", "pos_system"],
            frequency="hourly",
            owner="Operations Manager",
            created_at=datetime.now()
        ),
        KPIMetric(
            id="customer_satisfaction",
            name="Customer Satisfaction Score",
            description="Average customer satisfaction rating",
            category=KPICategory.CUSTOMER_EXPERIENCE,
            unit="rating",
            target_value=4.5,
            warning_threshold=4.0,
            critical_threshold=3.5,
            calculation_method="average",
            data_sources=["survey_system", "feedback_app"],
            frequency="daily",
            owner="Customer Experience Manager",
            created_at=datetime.now()
        ),
        KPIMetric(
            id="order_volume",
            name="Daily Order Volume",
            description="Total number of orders processed per day",
            category=KPICategory.FINANCIAL,
            unit="count",
            target_value=300.0,
            warning_threshold=250.0,
            critical_threshold=200.0,
            calculation_method="sum",
            data_sources=["order_system"],
            frequency="daily",
            owner="Business Manager",
            created_at=datetime.now()
        )
    ]
    
    for kpi in sample_kpis:
        success = await system.add_kpi_metric(kpi)
        print(f"   ✅ Added KPI: {kpi.name} - {success}")
    
    # 2. Run automated benchmarking
    print("\n2. Running Automated Benchmarking...")
    benchmarking_results = await system.run_automated_benchmarking()
    print(f"   📊 Processed KPIs: {benchmarking_results.get('processed_kpis', 0)}")
    print(f"   🎯 New Benchmarks: {benchmarking_results.get('new_benchmarks', 0)}")
    print(f"   ⚠️ Errors: {len(benchmarking_results.get('errors', []))}")
    
    # 3. Generate comprehensive report
    print("\n3. Generating Performance Report...")
    report = await system.generate_comprehensive_report(
        location_ids=["location_1", "location_2", "location_3"],
        period=BenchmarkPeriod.MONTHLY,
        report_type="executive_summary"
    )
    
    if report:
        print(f"   📄 Report Generated: {report.title}")
        print(f"   📈 Total KPIs: {report.kpi_summaries.get('total_kpis', 0)}")
        print(f"   🏆 Overall Score: {report.competitive_analysis.get('overall_score', 0.0):.1%}")
        print(f"   💪 Strengths: {len(report.competitive_analysis.get('strengths', []))}")
        print(f"   🎯 Improvement Areas: {len(report.competitive_analysis.get('competitive_gaps', []))}")
        
        print("\n   📋 Executive Summary:")
        print(f"   {report.executive_summary[:200]}...")
        
        print("\n   🎯 Top Recommendations:")
        for i, rec in enumerate(report.recommendations[:3], 1):
            print(f"   {i}. {rec}")
    
    # 4. Display KPI trend analysis
    print("\n4. KPI Performance Analysis...")
    
    kpi_values = await system.get_kpi_values()
    kpi_groups = {}
    for kv in kpi_values:
        if kv.kpi_id not in kpi_groups:
            kpi_groups[kv.kpi_id] = []
        kpi_groups[kv.kpi_id].append(kv)
    
    for kpi_id, values in kpi_groups.items():
        if values:
            avg_value = statistics.mean(v.value for v in values)
            avg_confidence = statistics.mean(v.confidence_score for v in values)
            avg_quality = statistics.mean(v.data_quality_score for v in values)
            
            print(f"   📊 {kpi_id}:")
            print(f"      Average Value: {avg_value:.2f}")
            print(f"      Data Confidence: {avg_confidence:.1%}")
            print(f"      Data Quality: {avg_quality:.1%}")
    
    # 5. Competitive position analysis
    print("\n5. Competitive Position Analysis...")
    
    if report and report.competitive_analysis:
        competitive_analysis = report.competitive_analysis
        
        print(f"   🏆 Overall Competitive Score: {competitive_analysis.get('overall_score', 0.0):.1%}")
        
        # Show competitive gaps
        gaps = competitive_analysis.get('competitive_gaps', [])
        if gaps:
            print(f"   ⚠️ Major Competitive Gaps ({len(gaps)}):")
            for gap in gaps[:3]:
                print(f"      • {gap['kpi_id']}: {gap['gap_size']:.1f} behind best competitor")
        
        # Show competitive strengths
        strengths = competitive_analysis.get('strengths', [])
        if strengths:
            print(f"   💪 Competitive Strengths ({len(strengths)}):")
            for strength in strengths[:3]:
                print(f"      • {strength['kpi_id']}: {strength['competitive_advantage']:.1f} above average")
    
    print("\n🎯 Performance Benchmarking Demo Complete!")
    print("   Features Demonstrated:")
    print("   ✅ KPI Metric Management")
    print("   ✅ Automated Data Collection & Calculation")
    print("   ✅ Competitive Benchmarking")
    print("   ✅ Automated Report Generation")
    print("   ✅ Performance Analysis & Recommendations")
    print("   ✅ Data Quality Assessment")

if __name__ == "__main__":
    asyncio.run(demo_performance_benchmarking())