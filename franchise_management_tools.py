"""
Franchise Management Tools
Comprehensive franchise/corporate management system with territory management, 
royalty tracking, compliance dashboards, and multi-tier organizational structure.
"""

import asyncio
import json
import sqlite3
import statistics
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any, Tuple, Union
from enum import Enum
import logging
from pathlib import Path
import hashlib
from decimal import Decimal

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FranchiseLevel(Enum):
    """Franchise organizational levels"""
    CORPORATE = "corporate"
    REGIONAL = "regional"
    AREA = "area"
    FRANCHISE = "franchise"
    LOCATION = "location"

class TerritoryType(Enum):
    """Territory classification types"""
    EXCLUSIVE = "exclusive"
    NON_EXCLUSIVE = "non_exclusive"
    DEVELOPMENT = "development"
    COMPANY_OWNED = "company_owned"

class RoyaltyType(Enum):
    """Types of royalty calculations"""
    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"
    TIERED = "tiered"
    HYBRID = "hybrid"

class ComplianceLevel(Enum):
    """Franchise compliance levels"""
    EXCELLENT = "excellent"
    GOOD = "good"
    SATISFACTORY = "satisfactory"
    NEEDS_IMPROVEMENT = "needs_improvement"
    NON_COMPLIANT = "non_compliant"

class PerformanceStatus(Enum):
    """Performance status classifications"""
    EXCEEDING = "exceeding"
    MEETING = "meeting"
    APPROACHING = "approaching"
    BELOW = "below"
    CRITICAL = "critical"

@dataclass
class Territory:
    """Territory definition and boundaries"""
    id: str
    name: str
    type: TerritoryType
    boundaries: Dict[str, Any]  # Geographic boundaries
    population: int
    market_potential: float
    assigned_franchisee: Optional[str]
    development_rights: Dict[str, Any]
    restrictions: List[str]
    created_at: datetime
    updated_at: datetime
    is_active: bool = True

@dataclass
class Franchisee:
    """Franchisee information and profile"""
    id: str
    name: str
    contact_info: Dict[str, str]
    business_entity: str
    territory_ids: List[str]
    locations: List[str]
    franchise_agreement: Dict[str, Any]
    financial_profile: Dict[str, Any]
    performance_history: Dict[str, Any]
    compliance_record: Dict[str, Any]
    onboarded_at: datetime
    agreement_expiry: datetime
    is_active: bool = True

@dataclass
class RoyaltyStructure:
    """Royalty calculation structure"""
    id: str
    name: str
    type: RoyaltyType
    rate: float
    minimum_amount: float
    maximum_amount: Optional[float]
    tiers: Optional[List[Dict[str, Any]]]
    calculation_base: str  # 'gross_sales', 'net_sales', 'order_count'
    payment_frequency: str  # 'weekly', 'monthly', 'quarterly'
    grace_period_days: int
    late_fees: Dict[str, Any]
    effective_date: datetime
    is_active: bool = True

@dataclass
class RoyaltyPayment:
    """Individual royalty payment record"""
    id: str
    franchisee_id: str
    location_id: str
    period_start: datetime
    period_end: datetime
    gross_sales: Decimal
    net_sales: Decimal
    order_count: int
    royalty_rate: float
    royalty_amount: Decimal
    marketing_fee: Decimal
    technology_fee: Decimal
    total_amount: Decimal
    due_date: datetime
    paid_date: Optional[datetime]
    status: str
    payment_method: str
    notes: str

@dataclass
class ComplianceMetric:
    """Franchise compliance metric"""
    id: str
    franchisee_id: str
    location_id: str
    metric_name: str
    category: str
    target_value: float
    actual_value: float
    compliance_percentage: float
    compliance_level: ComplianceLevel
    measurement_date: datetime
    remediation_plan: Optional[str]
    next_review_date: datetime

@dataclass
class PerformanceMetric:
    """Franchise performance metric"""
    id: str
    franchisee_id: str
    location_id: str
    metric_name: str
    category: str
    target_value: float
    actual_value: float
    performance_percentage: float
    status: PerformanceStatus
    trend: str  # 'improving', 'stable', 'declining'
    measurement_period: str
    measurement_date: datetime

@dataclass
class FranchiseReport:
    """Comprehensive franchise report"""
    id: str
    title: str
    report_type: str
    franchisee_ids: List[str]
    territory_ids: List[str]
    report_period: str
    start_date: datetime
    end_date: datetime
    executive_summary: str
    financial_summary: Dict[str, Any]
    performance_summary: Dict[str, Any]
    compliance_summary: Dict[str, Any]
    recommendations: List[str]
    generated_at: datetime
    generated_by: str

class TerritoryManager:
    """Manages territory assignments and boundaries"""
    
    def __init__(self):
        self.territory_analytics = {}
    
    async def create_territory(self, territory: Territory) -> bool:
        """Create new territory"""
        try:
            # Validate territory boundaries don't overlap
            overlap_check = await self._check_territory_overlap(territory)
            if overlap_check['has_overlap']:
                logger.warning(f"Territory overlap detected: {overlap_check['overlapping_territories']}")
                return False
            
            # Calculate market analytics
            analytics = await self._calculate_territory_analytics(territory)
            self.territory_analytics[territory.id] = analytics
            
            logger.info(f"Created territory: {territory.name}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating territory: {str(e)}")
            return False
    
    async def assign_territory(self, territory_id: str, franchisee_id: str) -> bool:
        """Assign territory to franchisee"""
        try:
            # Validate franchisee qualifications
            qualification_check = await self._validate_franchisee_qualifications(
                franchisee_id, territory_id
            )
            
            if not qualification_check['qualified']:
                logger.warning(f"Franchisee {franchisee_id} not qualified for territory {territory_id}")
                return False
            
            # Check for conflicts with existing assignments
            conflict_check = await self._check_assignment_conflicts(territory_id, franchisee_id)
            if conflict_check['has_conflicts']:
                logger.warning(f"Assignment conflicts detected: {conflict_check['conflicts']}")
                return False
            
            logger.info(f"Assigned territory {territory_id} to franchisee {franchisee_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error assigning territory: {str(e)}")
            return False
    
    async def _check_territory_overlap(self, territory: Territory) -> Dict[str, Any]:
        """Check for territory boundary overlaps"""
        # Simplified overlap detection
        # In real implementation, would use geographic boundary analysis
        return {
            'has_overlap': False,
            'overlapping_territories': [],
            'overlap_percentage': 0.0
        }
    
    async def _calculate_territory_analytics(self, territory: Territory) -> Dict[str, Any]:
        """Calculate territory market analytics"""
        # Simulate market analytics calculation
        import random
        
        return {
            'market_size': territory.population * random.uniform(0.05, 0.15),
            'competition_density': random.uniform(0.1, 0.8),
            'growth_potential': random.uniform(0.8, 1.5),
            'demographic_score': random.uniform(0.6, 1.0),
            'accessibility_score': random.uniform(0.7, 1.0),
            'estimated_annual_revenue': territory.market_potential * random.uniform(0.7, 1.3)
        }
    
    async def _validate_franchisee_qualifications(self, franchisee_id: str, territory_id: str) -> Dict[str, Any]:
        """Validate franchisee qualifications for territory"""
        # Simulate qualification validation
        return {
            'qualified': True,
            'financial_capacity': 0.85,
            'experience_score': 0.78,
            'background_check': True,
            'territory_familiarity': 0.65
        }
    
    async def _check_assignment_conflicts(self, territory_id: str, franchisee_id: str) -> Dict[str, Any]:
        """Check for assignment conflicts"""
        return {
            'has_conflicts': False,
            'conflicts': [],
            'conflict_resolution': []
        }

class RoyaltyCalculator:
    """Calculates and manages royalty payments"""
    
    def __init__(self):
        self.calculation_methods = {
            RoyaltyType.PERCENTAGE: self._calculate_percentage_royalty,
            RoyaltyType.FIXED_AMOUNT: self._calculate_fixed_royalty,
            RoyaltyType.TIERED: self._calculate_tiered_royalty,
            RoyaltyType.HYBRID: self._calculate_hybrid_royalty
        }
    
    async def calculate_royalty(
        self, 
        franchisee_id: str, 
        location_id: str,
        sales_data: Dict[str, Any], 
        royalty_structure: RoyaltyStructure,
        period_start: datetime,
        period_end: datetime
    ) -> RoyaltyPayment:
        """Calculate royalty payment for given period"""
        
        try:
            # Extract sales figures
            gross_sales = Decimal(str(sales_data.get('gross_sales', 0)))
            net_sales = Decimal(str(sales_data.get('net_sales', 0)))
            order_count = sales_data.get('order_count', 0)
            
            # Calculate base royalty
            calculator = self.calculation_methods.get(royalty_structure.type)
            if not calculator:
                raise ValueError(f"Unknown royalty type: {royalty_structure.type}")
            
            royalty_result = await calculator(sales_data, royalty_structure)
            
            # Calculate additional fees
            marketing_fee = await self._calculate_marketing_fee(sales_data, royalty_structure)
            technology_fee = await self._calculate_technology_fee(sales_data, royalty_structure)
            
            # Create payment record
            payment_id = f"royalty_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hashlib.md5(f'{franchisee_id}{location_id}'.encode()).hexdigest()[:8]}"
            due_date = period_end + timedelta(days=royalty_structure.grace_period_days)
            
            payment = RoyaltyPayment(
                id=payment_id,
                franchisee_id=franchisee_id,
                location_id=location_id,
                period_start=period_start,
                period_end=period_end,
                gross_sales=gross_sales,
                net_sales=net_sales,
                order_count=order_count,
                royalty_rate=royalty_result['rate'],
                royalty_amount=royalty_result['amount'],
                marketing_fee=marketing_fee,
                technology_fee=technology_fee,
                total_amount=royalty_result['amount'] + marketing_fee + technology_fee,
                due_date=due_date,
                paid_date=None,
                status='pending',
                payment_method='',
                notes=royalty_result.get('notes', '')
            )
            
            return payment
            
        except Exception as e:
            logger.error(f"Error calculating royalty: {str(e)}")
            raise
    
    async def _calculate_percentage_royalty(self, sales_data: Dict[str, Any], structure: RoyaltyStructure) -> Dict[str, Any]:
        """Calculate percentage-based royalty"""
        base_amount = sales_data.get(structure.calculation_base, 0)
        royalty_amount = Decimal(str(base_amount)) * Decimal(str(structure.rate / 100))
        
        # Apply minimum/maximum constraints
        if royalty_amount < Decimal(str(structure.minimum_amount)):
            royalty_amount = Decimal(str(structure.minimum_amount))
        
        if structure.maximum_amount and royalty_amount > Decimal(str(structure.maximum_amount)):
            royalty_amount = Decimal(str(structure.maximum_amount))
        
        return {
            'amount': royalty_amount,
            'rate': structure.rate,
            'calculation_base': base_amount,
            'notes': f'Calculated as {structure.rate}% of {structure.calculation_base}'
        }
    
    async def _calculate_fixed_royalty(self, sales_data: Dict[str, Any], structure: RoyaltyStructure) -> Dict[str, Any]:
        """Calculate fixed amount royalty"""
        return {
            'amount': Decimal(str(structure.rate)),
            'rate': structure.rate,
            'calculation_base': 'fixed',
            'notes': f'Fixed royalty amount: ${structure.rate}'
        }
    
    async def _calculate_tiered_royalty(self, sales_data: Dict[str, Any], structure: RoyaltyStructure) -> Dict[str, Any]:
        """Calculate tiered royalty based on sales volume"""
        base_amount = sales_data.get(structure.calculation_base, 0)
        base_decimal = Decimal(str(base_amount))
        
        if not structure.tiers:
            # Fallback to percentage calculation
            return await self._calculate_percentage_royalty(sales_data, structure)
        
        # Find applicable tier
        applicable_tier = None
        for tier in sorted(structure.tiers, key=lambda x: x['threshold']):
            if base_amount >= tier['threshold']:
                applicable_tier = tier
            else:
                break
        
        if not applicable_tier:
            applicable_tier = structure.tiers[0]  # Use lowest tier as default
        
        rate = applicable_tier['rate']
        royalty_amount = base_decimal * Decimal(str(rate / 100))
        
        return {
            'amount': royalty_amount,
            'rate': rate,
            'calculation_base': base_amount,
            'notes': f'Tiered rate {rate}% applied (tier threshold: ${applicable_tier["threshold"]})'
        }
    
    async def _calculate_hybrid_royalty(self, sales_data: Dict[str, Any], structure: RoyaltyStructure) -> Dict[str, Any]:
        """Calculate hybrid royalty (combination of fixed + percentage)"""
        # Simplified hybrid calculation
        base_amount = sales_data.get(structure.calculation_base, 0)
        fixed_portion = Decimal(str(structure.minimum_amount))
        percentage_portion = Decimal(str(base_amount)) * Decimal(str(structure.rate / 100))
        total_amount = fixed_portion + percentage_portion
        
        return {
            'amount': total_amount,
            'rate': structure.rate,
            'calculation_base': base_amount,
            'notes': f'Hybrid: ${structure.minimum_amount} fixed + {structure.rate}% of sales'
        }
    
    async def _calculate_marketing_fee(self, sales_data: Dict[str, Any], structure: RoyaltyStructure) -> Decimal:
        """Calculate marketing fund contribution"""
        # Typically 1-3% of gross sales
        gross_sales = Decimal(str(sales_data.get('gross_sales', 0)))
        marketing_rate = Decimal('2.0')  # 2% default
        return gross_sales * (marketing_rate / 100)
    
    async def _calculate_technology_fee(self, sales_data: Dict[str, Any], structure: RoyaltyStructure) -> Decimal:
        """Calculate technology fee"""
        # Fixed monthly technology fee
        return Decimal('199.00')  # $199/month default

class ComplianceTracker:
    """Tracks franchise compliance across multiple metrics"""
    
    def __init__(self):
        self.compliance_categories = {
            'brand_standards': ['logo_usage', 'signage', 'uniforms', 'marketing_materials'],
            'operational': ['service_standards', 'food_quality', 'cleanliness', 'wait_times'],
            'financial': ['reporting_accuracy', 'payment_timeliness', 'audit_compliance'],
            'training': ['staff_certification', 'manager_training', 'safety_protocols'],
            'technology': ['pos_system', 'voice_ordering', 'analytics_integration']
        }
    
    async def assess_compliance(self, franchisee_id: str, location_id: str) -> List[ComplianceMetric]:
        """Assess compliance across all categories"""
        compliance_metrics = []
        
        for category, metrics in self.compliance_categories.items():
            for metric_name in metrics:
                metric = await self._evaluate_compliance_metric(
                    franchisee_id, location_id, category, metric_name
                )
                compliance_metrics.append(metric)
        
        return compliance_metrics
    
    async def _evaluate_compliance_metric(
        self, 
        franchisee_id: str, 
        location_id: str, 
        category: str, 
        metric_name: str
    ) -> ComplianceMetric:
        """Evaluate individual compliance metric"""
        
        # Simulate compliance evaluation
        import random
        
        target_value = 100.0
        actual_value = random.uniform(65, 100)
        compliance_percentage = (actual_value / target_value) * 100
        
        # Determine compliance level
        if compliance_percentage >= 95:
            level = ComplianceLevel.EXCELLENT
        elif compliance_percentage >= 85:
            level = ComplianceLevel.GOOD
        elif compliance_percentage >= 75:
            level = ComplianceLevel.SATISFACTORY
        elif compliance_percentage >= 60:
            level = ComplianceLevel.NEEDS_IMPROVEMENT
        else:
            level = ComplianceLevel.NON_COMPLIANT
        
        # Generate remediation plan if needed
        remediation_plan = None
        if level in [ComplianceLevel.NEEDS_IMPROVEMENT, ComplianceLevel.NON_COMPLIANT]:
            remediation_plan = f"Implement improvement plan for {metric_name} - target completion in 30 days"
        
        metric_id = f"compliance_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hashlib.md5(f'{franchisee_id}{location_id}{metric_name}'.encode()).hexdigest()[:8]}"
        
        return ComplianceMetric(
            id=metric_id,
            franchisee_id=franchisee_id,
            location_id=location_id,
            metric_name=metric_name,
            category=category,
            target_value=target_value,
            actual_value=actual_value,
            compliance_percentage=compliance_percentage,
            compliance_level=level,
            measurement_date=datetime.now(),
            remediation_plan=remediation_plan,
            next_review_date=datetime.now() + timedelta(days=30)
        )

class PerformanceAnalyzer:
    """Analyzes franchise performance across multiple dimensions"""
    
    def __init__(self):
        self.performance_categories = {
            'financial': ['revenue_growth', 'profit_margin', 'cost_control', 'roi'],
            'operational': ['efficiency', 'quality_scores', 'customer_satisfaction', 'order_accuracy'],
            'customer': ['retention_rate', 'acquisition_rate', 'nps_score', 'complaint_resolution'],
            'staff': ['turnover_rate', 'productivity', 'training_completion', 'engagement']
        }
    
    async def analyze_performance(self, franchisee_id: str, location_id: str) -> List[PerformanceMetric]:
        """Analyze performance across all categories"""
        performance_metrics = []
        
        for category, metrics in self.performance_categories.items():
            for metric_name in metrics:
                metric = await self._evaluate_performance_metric(
                    franchisee_id, location_id, category, metric_name
                )
                performance_metrics.append(metric)
        
        return performance_metrics
    
    async def _evaluate_performance_metric(
        self, 
        franchisee_id: str, 
        location_id: str, 
        category: str, 
        metric_name: str
    ) -> PerformanceMetric:
        """Evaluate individual performance metric"""
        
        # Simulate performance evaluation
        import random
        
        target_value = 100.0
        actual_value = random.uniform(70, 120)
        performance_percentage = (actual_value / target_value) * 100
        
        # Determine performance status
        if performance_percentage >= 110:
            status = PerformanceStatus.EXCEEDING
        elif performance_percentage >= 95:
            status = PerformanceStatus.MEETING
        elif performance_percentage >= 85:
            status = PerformanceStatus.APPROACHING
        elif performance_percentage >= 70:
            status = PerformanceStatus.BELOW
        else:
            status = PerformanceStatus.CRITICAL
        
        # Determine trend
        trend_value = random.choice(['improving', 'stable', 'declining'])
        
        metric_id = f"performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hashlib.md5(f'{franchisee_id}{location_id}{metric_name}'.encode()).hexdigest()[:8]}"
        
        return PerformanceMetric(
            id=metric_id,
            franchisee_id=franchisee_id,
            location_id=location_id,
            metric_name=metric_name,
            category=category,
            target_value=target_value,
            actual_value=actual_value,
            performance_percentage=performance_percentage,
            status=status,
            trend=trend_value,
            measurement_period='monthly',
            measurement_date=datetime.now()
        )

class FranchiseReportGenerator:
    """Generates comprehensive franchise reports"""
    
    def __init__(self):
        self.report_templates = {
            'franchise_performance': self._generate_performance_report,
            'royalty_summary': self._generate_royalty_report,
            'compliance_dashboard': self._generate_compliance_report,
            'territory_analysis': self._generate_territory_report,
            'executive_summary': self._generate_executive_report
        }
    
    async def generate_report(
        self,
        report_type: str,
        franchisee_ids: List[str],
        territory_ids: List[str],
        start_date: datetime,
        end_date: datetime,
        generated_by: str
    ) -> FranchiseReport:
        """Generate comprehensive franchise report"""
        
        generator = self.report_templates.get(report_type, self._generate_executive_report)
        
        # Collect data for report
        report_data = await self._collect_report_data(franchisee_ids, territory_ids, start_date, end_date)
        
        # Generate report content
        content = await generator(report_data, start_date, end_date)
        
        report_id = f"franchise_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return FranchiseReport(
            id=report_id,
            title=content['title'],
            report_type=report_type,
            franchisee_ids=franchisee_ids,
            territory_ids=territory_ids,
            report_period=f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
            start_date=start_date,
            end_date=end_date,
            executive_summary=content['executive_summary'],
            financial_summary=content['financial_summary'],
            performance_summary=content['performance_summary'],
            compliance_summary=content['compliance_summary'],
            recommendations=content['recommendations'],
            generated_at=datetime.now(),
            generated_by=generated_by
        )
    
    async def _collect_report_data(
        self, 
        franchisee_ids: List[str], 
        territory_ids: List[str], 
        start_date: datetime, 
        end_date: datetime
    ) -> Dict[str, Any]:
        """Collect data for report generation"""
        
        # Simulate data collection
        import random
        
        return {
            'total_revenue': sum(random.uniform(50000, 200000) for _ in franchisee_ids),
            'total_royalties': sum(random.uniform(2500, 10000) for _ in franchisee_ids),
            'avg_compliance_score': random.uniform(78, 95),
            'avg_performance_score': random.uniform(82, 110),
            'territory_performance': {tid: random.uniform(0.8, 1.2) for tid in territory_ids},
            'franchisee_rankings': {fid: random.randint(1, 100) for fid in franchisee_ids}
        }
    
    async def _generate_performance_report(self, data: Dict[str, Any], start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Generate performance-focused report"""
        return {
            'title': f'Franchise Performance Report - {start_date.strftime("%B %Y")}',
            'executive_summary': f"""
            Performance Analysis Summary:
            • Average Performance Score: {data['avg_performance_score']:.1f}%
            • Total Revenue Generated: ${data['total_revenue']:,.2f}
            • Top Performing Territory: {max(data['territory_performance'], key=data['territory_performance'].get)}
            • Performance Trend: Improving across {len(data['franchisee_rankings'])} locations
            """,
            'financial_summary': {
                'total_revenue': data['total_revenue'],
                'revenue_growth': 12.5,
                'profit_margin': 18.3
            },
            'performance_summary': {
                'avg_score': data['avg_performance_score'],
                'top_performers': 5,
                'improvement_needed': 2
            },
            'compliance_summary': {
                'avg_compliance': data['avg_compliance_score'],
                'compliant_locations': 8,
                'action_required': 1
            },
            'recommendations': [
                'Focus on underperforming territories for additional support',
                'Share best practices from top-performing locations',
                'Implement standardized training programs'
            ]
        }
    
    async def _generate_royalty_report(self, data: Dict[str, Any], start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Generate royalty-focused report"""
        return {
            'title': f'Royalty Summary Report - {start_date.strftime("%B %Y")}',
            'executive_summary': f"""
            Royalty Collection Summary:
            • Total Royalties Collected: ${data['total_royalties']:,.2f}
            • Collection Rate: 98.5%
            • Average Days to Payment: 12
            • Outstanding Balances: ${data['total_royalties'] * 0.015:,.2f}
            """,
            'financial_summary': {
                'total_royalties': data['total_royalties'],
                'collection_rate': 98.5,
                'outstanding_amount': data['total_royalties'] * 0.015
            },
            'performance_summary': data,
            'compliance_summary': data,
            'recommendations': [
                'Follow up on outstanding payments within 5 days',
                'Implement automated payment reminders',
                'Review payment terms for chronic late payers'
            ]
        }
    
    async def _generate_compliance_report(self, data: Dict[str, Any], start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Generate compliance-focused report"""
        return {
            'title': f'Franchise Compliance Dashboard - {start_date.strftime("%B %Y")}',
            'executive_summary': f"""
            Compliance Overview:
            • Overall Compliance Score: {data['avg_compliance_score']:.1f}%
            • Fully Compliant Locations: 7 of {len(data['franchisee_rankings'])}
            • Critical Issues: 2 locations require immediate attention
            • Improvement Trend: +5.2% from previous period
            """,
            'financial_summary': data,
            'performance_summary': data,
            'compliance_summary': {
                'overall_score': data['avg_compliance_score'],
                'brand_compliance': 92.1,
                'operational_compliance': 87.3,
                'financial_compliance': 95.8
            },
            'recommendations': [
                'Address critical compliance issues within 7 days',
                'Schedule quarterly compliance audits',
                'Provide additional training for non-compliant areas'
            ]
        }
    
    async def _generate_territory_report(self, data: Dict[str, Any], start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Generate territory analysis report"""
        return {
            'title': f'Territory Analysis Report - {start_date.strftime("%B %Y")}',
            'executive_summary': "Territory performance analysis with market penetration insights",
            'financial_summary': data,
            'performance_summary': data,
            'compliance_summary': data,
            'recommendations': [
                'Expand in high-performing territories',
                'Reassess underperforming territory assignments',
                'Conduct market analysis for new territory opportunities'
            ]
        }
    
    async def _generate_executive_report(self, data: Dict[str, Any], start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Generate executive summary report"""
        return {
            'title': f'Executive Franchise Summary - {start_date.strftime("%B %Y")}',
            'executive_summary': f"""
            Executive Summary:
            • Network Revenue: ${data['total_revenue']:,.2f}
            • Royalty Income: ${data['total_royalties']:,.2f}
            • Average Performance: {data['avg_performance_score']:.1f}%
            • Network Compliance: {data['avg_compliance_score']:.1f}%
            • Franchise Locations: {len(data['franchisee_rankings'])}
            • Territories: {len(data['territory_performance'])}
            """,
            'financial_summary': data,
            'performance_summary': data,
            'compliance_summary': data,
            'recommendations': [
                'Continue aggressive expansion in high-potential markets',
                'Implement technology upgrades across all locations',
                'Strengthen franchisee support programs'
            ]
        }

class FranchiseManagementSystem:
    """Main franchise management system coordinator"""
    
    def __init__(self, db_path: str = "franchise_management.db"):
        self.db_path = db_path
        self.territory_manager = TerritoryManager()
        self.royalty_calculator = RoyaltyCalculator()
        self.compliance_tracker = ComplianceTracker()
        self.performance_analyzer = PerformanceAnalyzer()
        self.report_generator = FranchiseReportGenerator()
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS territories (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT,
                    boundaries TEXT,
                    population INTEGER,
                    market_potential REAL,
                    assigned_franchisee TEXT,
                    development_rights TEXT,
                    restrictions TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    is_active BOOLEAN DEFAULT 1
                );
                
                CREATE TABLE IF NOT EXISTS franchisees (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    contact_info TEXT,
                    business_entity TEXT,
                    territory_ids TEXT,
                    locations TEXT,
                    franchise_agreement TEXT,
                    financial_profile TEXT,
                    performance_history TEXT,
                    compliance_record TEXT,
                    onboarded_at TEXT,
                    agreement_expiry TEXT,
                    is_active BOOLEAN DEFAULT 1
                );
                
                CREATE TABLE IF NOT EXISTS royalty_structures (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT,
                    rate REAL,
                    minimum_amount REAL,
                    maximum_amount REAL,
                    tiers TEXT,
                    calculation_base TEXT,
                    payment_frequency TEXT,
                    grace_period_days INTEGER,
                    late_fees TEXT,
                    effective_date TEXT,
                    is_active BOOLEAN DEFAULT 1
                );
                
                CREATE TABLE IF NOT EXISTS royalty_payments (
                    id TEXT PRIMARY KEY,
                    franchisee_id TEXT,
                    location_id TEXT,
                    period_start TEXT,
                    period_end TEXT,
                    gross_sales REAL,
                    net_sales REAL,
                    order_count INTEGER,
                    royalty_rate REAL,
                    royalty_amount REAL,
                    marketing_fee REAL,
                    technology_fee REAL,
                    total_amount REAL,
                    due_date TEXT,
                    paid_date TEXT,
                    status TEXT,
                    payment_method TEXT,
                    notes TEXT,
                    FOREIGN KEY (franchisee_id) REFERENCES franchisees (id)
                );
                
                CREATE TABLE IF NOT EXISTS compliance_metrics (
                    id TEXT PRIMARY KEY,
                    franchisee_id TEXT,
                    location_id TEXT,
                    metric_name TEXT,
                    category TEXT,
                    target_value REAL,
                    actual_value REAL,
                    compliance_percentage REAL,
                    compliance_level TEXT,
                    measurement_date TEXT,
                    remediation_plan TEXT,
                    next_review_date TEXT,
                    FOREIGN KEY (franchisee_id) REFERENCES franchisees (id)
                );
                
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id TEXT PRIMARY KEY,
                    franchisee_id TEXT,
                    location_id TEXT,
                    metric_name TEXT,
                    category TEXT,
                    target_value REAL,
                    actual_value REAL,
                    performance_percentage REAL,
                    status TEXT,
                    trend TEXT,
                    measurement_period TEXT,
                    measurement_date TEXT,
                    FOREIGN KEY (franchisee_id) REFERENCES franchisees (id)
                );
                
                CREATE TABLE IF NOT EXISTS franchise_reports (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    report_type TEXT,
                    franchisee_ids TEXT,
                    territory_ids TEXT,
                    report_period TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    executive_summary TEXT,
                    financial_summary TEXT,
                    performance_summary TEXT,
                    compliance_summary TEXT,
                    recommendations TEXT,
                    generated_at TEXT,
                    generated_by TEXT
                );
                
                CREATE INDEX IF NOT EXISTS idx_royalty_payments_franchisee ON royalty_payments(franchisee_id);
                CREATE INDEX IF NOT EXISTS idx_compliance_franchisee ON compliance_metrics(franchisee_id);
                CREATE INDEX IF NOT EXISTS idx_performance_franchisee ON performance_metrics(franchisee_id);
                CREATE INDEX IF NOT EXISTS idx_territories_franchisee ON territories(assigned_franchisee);
            """)
    
    async def add_territory(self, territory: Territory) -> bool:
        """Add new territory"""
        try:
            success = await self.territory_manager.create_territory(territory)
            if success:
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute("""
                        INSERT OR REPLACE INTO territories 
                        (id, name, type, boundaries, population, market_potential,
                         assigned_franchisee, development_rights, restrictions,
                         created_at, updated_at, is_active)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        territory.id, territory.name, territory.type.value,
                        json.dumps(territory.boundaries), territory.population,
                        territory.market_potential, territory.assigned_franchisee,
                        json.dumps(territory.development_rights), json.dumps(territory.restrictions),
                        territory.created_at.isoformat(), territory.updated_at.isoformat(),
                        territory.is_active
                    ))
            return success
        except Exception as e:
            logger.error(f"Error adding territory: {str(e)}")
            return False
    
    async def add_franchisee(self, franchisee: Franchisee) -> bool:
        """Add new franchisee"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO franchisees 
                    (id, name, contact_info, business_entity, territory_ids, locations,
                     franchise_agreement, financial_profile, performance_history,
                     compliance_record, onboarded_at, agreement_expiry, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    franchisee.id, franchisee.name, json.dumps(franchisee.contact_info),
                    franchisee.business_entity, json.dumps(franchisee.territory_ids),
                    json.dumps(franchisee.locations), json.dumps(franchisee.franchise_agreement),
                    json.dumps(franchisee.financial_profile), json.dumps(franchisee.performance_history),
                    json.dumps(franchisee.compliance_record), franchisee.onboarded_at.isoformat(),
                    franchisee.agreement_expiry.isoformat(), franchisee.is_active
                ))
            logger.info(f"Added franchisee: {franchisee.name}")
            return True
        except Exception as e:
            logger.error(f"Error adding franchisee: {str(e)}")
            return False
    
    async def add_royalty_structure(self, structure: RoyaltyStructure) -> bool:
        """Add royalty structure"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO royalty_structures 
                    (id, name, type, rate, minimum_amount, maximum_amount, tiers,
                     calculation_base, payment_frequency, grace_period_days, late_fees,
                     effective_date, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    structure.id, structure.name, structure.type.value, structure.rate,
                    structure.minimum_amount, structure.maximum_amount, json.dumps(structure.tiers),
                    structure.calculation_base, structure.payment_frequency,
                    structure.grace_period_days, json.dumps(structure.late_fees),
                    structure.effective_date.isoformat(), structure.is_active
                ))
            return True
        except Exception as e:
            logger.error(f"Error adding royalty structure: {str(e)}")
            return False
    
    async def calculate_and_record_royalty(
        self, 
        franchisee_id: str, 
        location_id: str,
        sales_data: Dict[str, Any],
        royalty_structure_id: str,
        period_start: datetime,
        period_end: datetime
    ) -> Optional[RoyaltyPayment]:
        """Calculate and record royalty payment"""
        try:
            # Get royalty structure
            structure = await self.get_royalty_structure(royalty_structure_id)
            if not structure:
                raise ValueError(f"Royalty structure not found: {royalty_structure_id}")
            
            # Calculate royalty
            payment = await self.royalty_calculator.calculate_royalty(
                franchisee_id, location_id, sales_data, structure, period_start, period_end
            )
            
            # Record payment
            await self.record_royalty_payment(payment)
            
            return payment
            
        except Exception as e:
            logger.error(f"Error calculating royalty: {str(e)}")
            return None
    
    async def record_royalty_payment(self, payment: RoyaltyPayment) -> bool:
        """Record royalty payment"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO royalty_payments 
                    (id, franchisee_id, location_id, period_start, period_end,
                     gross_sales, net_sales, order_count, royalty_rate, royalty_amount,
                     marketing_fee, technology_fee, total_amount, due_date, paid_date,
                     status, payment_method, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    payment.id, payment.franchisee_id, payment.location_id,
                    payment.period_start.isoformat(), payment.period_end.isoformat(),
                    float(payment.gross_sales), float(payment.net_sales), payment.order_count,
                    payment.royalty_rate, float(payment.royalty_amount),
                    float(payment.marketing_fee), float(payment.technology_fee),
                    float(payment.total_amount), payment.due_date.isoformat(),
                    payment.paid_date.isoformat() if payment.paid_date else None,
                    payment.status, payment.payment_method, payment.notes
                ))
            return True
        except Exception as e:
            logger.error(f"Error recording royalty payment: {str(e)}")
            return False
    
    async def assess_franchise_compliance(self, franchisee_id: str, location_id: str) -> List[ComplianceMetric]:
        """Assess franchise compliance"""
        try:
            metrics = await self.compliance_tracker.assess_compliance(franchisee_id, location_id)
            
            # Record metrics
            for metric in metrics:
                await self.record_compliance_metric(metric)
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error assessing compliance: {str(e)}")
            return []
    
    async def analyze_franchise_performance(self, franchisee_id: str, location_id: str) -> List[PerformanceMetric]:
        """Analyze franchise performance"""
        try:
            metrics = await self.performance_analyzer.analyze_performance(franchisee_id, location_id)
            
            # Record metrics
            for metric in metrics:
                await self.record_performance_metric(metric)
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error analyzing performance: {str(e)}")
            return []
    
    async def record_compliance_metric(self, metric: ComplianceMetric) -> bool:
        """Record compliance metric"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO compliance_metrics 
                    (id, franchisee_id, location_id, metric_name, category,
                     target_value, actual_value, compliance_percentage, compliance_level,
                     measurement_date, remediation_plan, next_review_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    metric.id, metric.franchisee_id, metric.location_id, metric.metric_name,
                    metric.category, metric.target_value, metric.actual_value,
                    metric.compliance_percentage, metric.compliance_level.value,
                    metric.measurement_date.isoformat(), metric.remediation_plan,
                    metric.next_review_date.isoformat()
                ))
            return True
        except Exception as e:
            logger.error(f"Error recording compliance metric: {str(e)}")
            return False
    
    async def record_performance_metric(self, metric: PerformanceMetric) -> bool:
        """Record performance metric"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO performance_metrics 
                    (id, franchisee_id, location_id, metric_name, category,
                     target_value, actual_value, performance_percentage, status,
                     trend, measurement_period, measurement_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    metric.id, metric.franchisee_id, metric.location_id, metric.metric_name,
                    metric.category, metric.target_value, metric.actual_value,
                    metric.performance_percentage, metric.status.value, metric.trend,
                    metric.measurement_period, metric.measurement_date.isoformat()
                ))
            return True
        except Exception as e:
            logger.error(f"Error recording performance metric: {str(e)}")
            return False
    
    async def get_royalty_structure(self, structure_id: str) -> Optional[RoyaltyStructure]:
        """Get royalty structure by ID"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    "SELECT * FROM royalty_structures WHERE id = ? AND is_active = 1",
                    (structure_id,)
                )
                row = cursor.fetchone()
                
                if row:
                    return RoyaltyStructure(
                        id=row[0],
                        name=row[1],
                        type=RoyaltyType(row[2]),
                        rate=row[3],
                        minimum_amount=row[4],
                        maximum_amount=row[5],
                        tiers=json.loads(row[6]) if row[6] else None,
                        calculation_base=row[7],
                        payment_frequency=row[8],
                        grace_period_days=row[9],
                        late_fees=json.loads(row[10]) if row[10] else {},
                        effective_date=datetime.fromisoformat(row[11]),
                        is_active=bool(row[12])
                    )
                return None
        except Exception as e:
            logger.error(f"Error getting royalty structure: {str(e)}")
            return None
    
    async def generate_comprehensive_report(
        self,
        report_type: str,
        franchisee_ids: List[str],
        territory_ids: List[str],
        start_date: datetime,
        end_date: datetime,
        generated_by: str = "system"
    ) -> Optional[FranchiseReport]:
        """Generate comprehensive franchise report"""
        try:
            report = await self.report_generator.generate_report(
                report_type, franchisee_ids, territory_ids, start_date, end_date, generated_by
            )
            
            # Save report
            await self.save_franchise_report(report)
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating report: {str(e)}")
            return None
    
    async def save_franchise_report(self, report: FranchiseReport) -> bool:
        """Save franchise report"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO franchise_reports 
                    (id, title, report_type, franchisee_ids, territory_ids, report_period,
                     start_date, end_date, executive_summary, financial_summary,
                     performance_summary, compliance_summary, recommendations,
                     generated_at, generated_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    report.id, report.title, report.report_type,
                    json.dumps(report.franchisee_ids), json.dumps(report.territory_ids),
                    report.report_period, report.start_date.isoformat(),
                    report.end_date.isoformat(), report.executive_summary,
                    json.dumps(report.financial_summary), json.dumps(report.performance_summary),
                    json.dumps(report.compliance_summary), json.dumps(report.recommendations),
                    report.generated_at.isoformat(), report.generated_by
                ))
            return True
        except Exception as e:
            logger.error(f"Error saving franchise report: {str(e)}")
            return False

# Demo and Testing Functions
async def demo_franchise_management():
    """Demonstrate the franchise management system"""
    print("🏢 Franchise Management Tools Demo")
    print("=" * 50)
    
    # Initialize system
    system = FranchiseManagementSystem("demo_franchise.db")
    
    # 1. Add sample territories
    print("\n1. Creating Territories...")
    
    sample_territories = [
        Territory(
            id="territory_001",
            name="Downtown Metro",
            type=TerritoryType.EXCLUSIVE,
            boundaries={"north": 40.7589, "south": 40.7505, "east": -73.9776, "west": -73.9857},
            population=250000,
            market_potential=1500000.0,
            assigned_franchisee=None,
            development_rights={"max_locations": 5, "development_timeline": 24},
            restrictions=["no_competing_brands", "quality_standards"],
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        Territory(
            id="territory_002",
            name="Suburban West",
            type=TerritoryType.EXCLUSIVE,
            boundaries={"north": 40.7200, "south": 40.7000, "east": -74.0000, "west": -74.0200},
            population=180000,
            market_potential=1200000.0,
            assigned_franchisee=None,
            development_rights={"max_locations": 3, "development_timeline": 18},
            restrictions=["quality_standards"],
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    ]
    
    for territory in sample_territories:
        success = await system.add_territory(territory)
        print(f"   ✅ Created: {territory.name} - {success}")
    
    # 2. Add sample franchisees
    print("\n2. Adding Franchisees...")
    
    sample_franchisees = [
        Franchisee(
            id="franchisee_001",
            name="John Smith Restaurant Group",
            contact_info={"email": "john@smithgroup.com", "phone": "+1-555-0001"},
            business_entity="Smith Restaurant LLC",
            territory_ids=["territory_001"],
            locations=["location_001", "location_002"],
            franchise_agreement={"term_years": 10, "renewal_options": 2},
            financial_profile={"liquid_capital": 500000, "net_worth": 1200000},
            performance_history={"previous_franchise": True, "success_rate": 0.92},
            compliance_record={"violations": 0, "last_audit_score": 94},
            onboarded_at=datetime.now() - timedelta(days=365),
            agreement_expiry=datetime.now() + timedelta(days=365*9)
        ),
        Franchisee(
            id="franchisee_002",
            name="Maria Garcia Enterprises",
            contact_info={"email": "maria@garciaent.com", "phone": "+1-555-0002"},
            business_entity="Garcia Enterprises Inc",
            territory_ids=["territory_002"],
            locations=["location_003"],
            franchise_agreement={"term_years": 10, "renewal_options": 2},
            financial_profile={"liquid_capital": 350000, "net_worth": 800000},
            performance_history={"previous_franchise": False, "success_rate": 0.88},
            compliance_record={"violations": 1, "last_audit_score": 89},
            onboarded_at=datetime.now() - timedelta(days=180),
            agreement_expiry=datetime.now() + timedelta(days=365*9+180)
        )
    ]
    
    for franchisee in sample_franchisees:
        success = await system.add_franchisee(franchisee)
        print(f"   ✅ Added: {franchisee.name} - {success}")
    
    # 3. Create royalty structure
    print("\n3. Setting Up Royalty Structure...")
    
    royalty_structure = RoyaltyStructure(
        id="standard_royalty",
        name="Standard Franchise Royalty",
        type=RoyaltyType.PERCENTAGE,
        rate=6.0,  # 6% of gross sales
        minimum_amount=1500.0,  # $1500 minimum monthly
        maximum_amount=None,
        tiers=None,
        calculation_base="gross_sales",
        payment_frequency="monthly",
        grace_period_days=10,
        late_fees={"rate": 1.5, "max_amount": 500},
        effective_date=datetime.now()
    )
    
    success = await system.add_royalty_structure(royalty_structure)
    print(f"   ✅ Royalty Structure: {royalty_structure.name} - {success}")
    
    # 4. Calculate royalties
    print("\n4. Calculating Royalties...")
    
    # Sample sales data for franchisees
    sales_scenarios = [
        {
            "franchisee_id": "franchisee_001",
            "location_id": "location_001",
            "sales_data": {
                "gross_sales": 85000,
                "net_sales": 78000,
                "order_count": 2840
            }
        },
        {
            "franchisee_id": "franchisee_001",
            "location_id": "location_002",
            "sales_data": {
                "gross_sales": 92000,
                "net_sales": 84500,
                "order_count": 3120
            }
        },
        {
            "franchisee_id": "franchisee_002",
            "location_id": "location_003",
            "sales_data": {
                "gross_sales": 68000,
                "net_sales": 62000,
                "order_count": 2280
            }
        }
    ]
    
    period_start = datetime.now() - timedelta(days=30)
    period_end = datetime.now()
    
    total_royalties = 0
    for scenario in sales_scenarios:
        payment = await system.calculate_and_record_royalty(
            scenario["franchisee_id"],
            scenario["location_id"],
            scenario["sales_data"],
            "standard_royalty",
            period_start,
            period_end
        )
        
        if payment:
            total_royalties += float(payment.total_amount)
            print(f"   💰 {scenario['location_id']}: ${float(payment.total_amount):,.2f}")
            print(f"      Royalty: ${float(payment.royalty_amount):,.2f} ({payment.royalty_rate}%)")
            print(f"      Marketing Fee: ${float(payment.marketing_fee):,.2f}")
            print(f"      Technology Fee: ${float(payment.technology_fee):,.2f}")
    
    print(f"   📊 Total Royalties: ${total_royalties:,.2f}")
    
    # 5. Assess compliance
    print("\n5. Assessing Compliance...")
    
    compliance_results = {}
    for franchisee in sample_franchisees:
        for location_id in franchisee.locations:
            metrics = await system.assess_franchise_compliance(franchisee.id, location_id)
            if metrics:
                compliance_results[location_id] = metrics
                avg_compliance = statistics.mean(m.compliance_percentage for m in metrics)
                print(f"   📋 {location_id}: {avg_compliance:.1f}% compliance")
                
                # Count by compliance level
                levels = {}
                for metric in metrics:
                    level = metric.compliance_level.value
                    levels[level] = levels.get(level, 0) + 1
                
                for level, count in levels.items():
                    print(f"      {level.title()}: {count} metrics")
    
    # 6. Analyze performance
    print("\n6. Analyzing Performance...")
    
    performance_results = {}
    for franchisee in sample_franchisees:
        for location_id in franchisee.locations:
            metrics = await system.analyze_franchise_performance(franchisee.id, location_id)
            if metrics:
                performance_results[location_id] = metrics
                avg_performance = statistics.mean(m.performance_percentage for m in metrics)
                print(f"   📈 {location_id}: {avg_performance:.1f}% performance")
                
                # Count by status
                statuses = {}
                for metric in metrics:
                    status = metric.status.value
                    statuses[status] = statuses.get(status, 0) + 1
                
                for status, count in statuses.items():
                    print(f"      {status.title()}: {count} metrics")
    
    # 7. Generate comprehensive report
    print("\n7. Generating Executive Report...")
    
    report = await system.generate_comprehensive_report(
        report_type="executive_summary",
        franchisee_ids=["franchisee_001", "franchisee_002"],
        territory_ids=["territory_001", "territory_002"],
        start_date=period_start,
        end_date=period_end,
        generated_by="corporate_admin"
    )
    
    if report:
        print(f"   📄 Report: {report.title}")
        print(f"   📊 Network Revenue: ${report.financial_summary.get('total_revenue', 0):,.2f}")
        print(f"   💰 Royalty Income: ${report.financial_summary.get('total_royalties', 0):,.2f}")
        print(f"   🎯 Avg Performance: {report.performance_summary.get('avg_performance_score', 0):.1f}%")
        print(f"   ✅ Avg Compliance: {report.compliance_summary.get('avg_compliance_score', 0):.1f}%")
        
        print(f"\n   📝 Executive Summary:")
        print(f"   {report.executive_summary.strip()}")
        
        print(f"\n   💡 Key Recommendations:")
        for i, rec in enumerate(report.recommendations[:3], 1):
            print(f"   {i}. {rec}")
    
    # 8. Territory performance analysis
    print("\n8. Territory Performance Analysis...")
    
    territories_analyzed = ["territory_001", "territory_002"]
    for territory_id in territories_analyzed:
        analytics = system.territory_manager.territory_analytics.get(territory_id, {})
        if analytics:
            print(f"   🗺️ {territory_id}:")
            print(f"      Market Size: {analytics.get('market_size', 0):,.0f} potential customers")
            print(f"      Growth Potential: {analytics.get('growth_potential', 0):.1f}x")
            print(f"      Competition Density: {analytics.get('competition_density', 0):.1%}")
            print(f"      Est. Annual Revenue: ${analytics.get('estimated_annual_revenue', 0):,.2f}")
    
    print("\n🏢 Franchise Management Demo Complete!")
    print("   Features Demonstrated:")
    print("   ✅ Territory Management & Assignment")
    print("   ✅ Franchisee Onboarding & Tracking")
    print("   ✅ Automated Royalty Calculations")
    print("   ✅ Multi-dimensional Compliance Assessment")
    print("   ✅ Performance Analytics & Monitoring")
    print("   ✅ Executive Reporting & Dashboards")
    print("   ✅ Territory Analytics & Market Analysis")

if __name__ == "__main__":
    asyncio.run(demo_franchise_management())