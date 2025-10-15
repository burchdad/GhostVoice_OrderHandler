"""
Brand Consistency Engine
Automated quality checks, compliance monitoring, and brand enforcement system.
Ensures consistent brand experience across all restaurant locations with real-time monitoring and alerts.
"""

import asyncio
import json
import sqlite3
import re
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any, Tuple, Union
from enum import Enum
import logging
from pathlib import Path
import hashlib
import difflib

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ComplianceCategory(Enum):
    """Categories of brand compliance checks"""
    VOICE_SCRIPT = "voice_script"
    MENU_CONTENT = "menu_content"
    PRICING = "pricing"
    PROMOTIONAL = "promotional"
    CUSTOMER_SERVICE = "customer_service"
    OPERATIONAL = "operational"
    VISUAL_BRAND = "visual_brand"
    REGULATORY = "regulatory"

class ViolationSeverity(Enum):
    """Severity levels for compliance violations"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"

class CheckType(Enum):
    """Types of consistency checks"""
    EXACT_MATCH = "exact_match"
    FUZZY_MATCH = "fuzzy_match"
    PATTERN_MATCH = "pattern_match"
    RANGE_CHECK = "range_check"
    CONTENT_ANALYSIS = "content_analysis"
    TEMPLATE_VALIDATION = "template_validation"

class ComplianceStatus(Enum):
    """Status of compliance checks"""
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    NEEDS_REVIEW = "needs_review"
    PENDING = "pending"
    EXEMPT = "exempt"

@dataclass
class BrandStandard:
    """Brand standard definition"""
    id: str
    name: str
    description: str
    category: ComplianceCategory
    check_type: CheckType
    expected_value: Union[str, Dict, List]
    tolerance: Optional[float]
    severity: ViolationSeverity
    auto_fix: bool
    validation_rules: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    is_active: bool = True

@dataclass
class ComplianceCheck:
    """Individual compliance check record"""
    id: str
    standard_id: str
    location_id: str
    actual_value: Union[str, Dict, List]
    expected_value: Union[str, Dict, List]
    status: ComplianceStatus
    similarity_score: float
    violation_details: List[str]
    auto_fix_applied: bool
    checked_at: datetime
    checked_by: str
    context: Dict[str, Any]

@dataclass
class ViolationAlert:
    """Compliance violation alert"""
    id: str
    check_id: str
    standard_id: str
    location_id: str
    severity: ViolationSeverity
    title: str
    description: str
    recommended_action: str
    deadline: datetime
    assigned_to: str
    status: str
    created_at: datetime
    resolved_at: Optional[datetime] = None

@dataclass
class ComplianceReport:
    """Compliance status report"""
    id: str
    title: str
    location_ids: List[str]
    report_period: str
    start_date: datetime
    end_date: datetime
    overall_score: float
    category_scores: Dict[str, float]
    violations_summary: Dict[str, int]
    recommendations: List[str]
    generated_at: datetime

class BrandStandardValidator:
    """Validates content against brand standards"""
    
    def __init__(self):
        self.validation_methods = {
            CheckType.EXACT_MATCH: self._validate_exact_match,
            CheckType.FUZZY_MATCH: self._validate_fuzzy_match,
            CheckType.PATTERN_MATCH: self._validate_pattern_match,
            CheckType.RANGE_CHECK: self._validate_range_check,
            CheckType.CONTENT_ANALYSIS: self._validate_content_analysis,
            CheckType.TEMPLATE_VALIDATION: self._validate_template
        }
    
    async def validate_standard(
        self, 
        standard: BrandStandard, 
        actual_value: Union[str, Dict, List],
        location_id: str
    ) -> ComplianceCheck:
        """Validate actual value against brand standard"""
        
        check_id = f"check_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hashlib.md5(str(actual_value).encode()).hexdigest()[:8]}"
        
        try:
            validator = self.validation_methods.get(standard.check_type)
            if not validator:
                raise ValueError(f"Unknown check type: {standard.check_type}")
            
            validation_result = await validator(standard, actual_value)
            
            # Determine compliance status
            status = self._determine_compliance_status(
                validation_result["similarity_score"], 
                standard.tolerance or 0.95
            )
            
            return ComplianceCheck(
                id=check_id,
                standard_id=standard.id,
                location_id=location_id,
                actual_value=actual_value,
                expected_value=standard.expected_value,
                status=status,
                similarity_score=validation_result["similarity_score"],
                violation_details=validation_result["violations"],
                auto_fix_applied=False,
                checked_at=datetime.now(),
                checked_by="system",
                context=validation_result.get("context", {})
            )
            
        except Exception as e:
            logger.error(f"Error validating standard {standard.id}: {str(e)}")
            return ComplianceCheck(
                id=check_id,
                standard_id=standard.id,
                location_id=location_id,
                actual_value=actual_value,
                expected_value=standard.expected_value,
                status=ComplianceStatus.NEEDS_REVIEW,
                similarity_score=0.0,
                violation_details=[f"Validation error: {str(e)}"],
                auto_fix_applied=False,
                checked_at=datetime.now(),
                checked_by="system",
                context={"error": str(e)}
            )
    
    async def _validate_exact_match(self, standard: BrandStandard, actual_value: Any) -> Dict[str, Any]:
        """Validate exact match against expected value"""
        expected = standard.expected_value
        
        if isinstance(expected, str) and isinstance(actual_value, str):
            # String comparison
            matches = actual_value.strip() == expected.strip()
            similarity = 1.0 if matches else 0.0
            violations = [] if matches else ["Content does not match exactly"]
            
        elif isinstance(expected, dict) and isinstance(actual_value, dict):
            # Dictionary comparison
            matches = expected == actual_value
            similarity = 1.0 if matches else 0.0
            violations = [] if matches else self._compare_dicts(expected, actual_value)
            
        elif isinstance(expected, list) and isinstance(actual_value, list):
            # List comparison
            matches = expected == actual_value
            similarity = 1.0 if matches else 0.0
            violations = [] if matches else self._compare_lists(expected, actual_value)
            
        else:
            similarity = 0.0
            violations = ["Type mismatch between expected and actual values"]
        
        return {
            "similarity_score": similarity,
            "violations": violations,
            "context": {"check_type": "exact_match"}
        }
    
    async def _validate_fuzzy_match(self, standard: BrandStandard, actual_value: Any) -> Dict[str, Any]:
        """Validate fuzzy match with similarity threshold"""
        expected = str(standard.expected_value)
        actual = str(actual_value)
        
        # Calculate similarity using difflib
        similarity = difflib.SequenceMatcher(None, expected.lower(), actual.lower()).ratio()
        
        violations = []
        if similarity < (standard.tolerance or 0.8):
            # Find specific differences
            differ = difflib.unified_diff(
                expected.splitlines(keepends=True),
                actual.splitlines(keepends=True),
                fromfile='expected',
                tofile='actual'
            )
            violations = [line.strip() for line in differ if line.startswith(('+', '-')) and not line.startswith(('+++', '---'))]
        
        return {
            "similarity_score": similarity,
            "violations": violations,
            "context": {
                "check_type": "fuzzy_match",
                "expected_length": len(expected),
                "actual_length": len(actual)
            }
        }
    
    async def _validate_pattern_match(self, standard: BrandStandard, actual_value: Any) -> Dict[str, Any]:
        """Validate against regex pattern"""
        pattern = standard.expected_value
        actual = str(actual_value)
        
        violations = []
        similarity = 0.0
        
        try:
            if isinstance(pattern, str):
                match = re.search(pattern, actual, re.IGNORECASE)
                similarity = 1.0 if match else 0.0
                if not match:
                    violations.append(f"Content does not match pattern: {pattern}")
            elif isinstance(pattern, dict):
                # Multiple patterns
                matches = 0
                total_patterns = len(pattern)
                
                for pattern_name, pattern_regex in pattern.items():
                    if re.search(pattern_regex, actual, re.IGNORECASE):
                        matches += 1
                    else:
                        violations.append(f"Missing required pattern '{pattern_name}': {pattern_regex}")
                
                similarity = matches / total_patterns if total_patterns > 0 else 0.0
            
        except re.error as e:
            violations.append(f"Invalid regex pattern: {str(e)}")
            similarity = 0.0
        
        return {
            "similarity_score": similarity,
            "violations": violations,
            "context": {"check_type": "pattern_match", "pattern": pattern}
        }
    
    async def _validate_range_check(self, standard: BrandStandard, actual_value: Any) -> Dict[str, Any]:
        """Validate numeric value within acceptable range"""
        violations = []
        similarity = 0.0
        
        try:
            actual_num = float(actual_value)
            expected_range = standard.expected_value
            
            if isinstance(expected_range, dict) and 'min' in expected_range and 'max' in expected_range:
                min_val = float(expected_range['min'])
                max_val = float(expected_range['max'])
                
                if min_val <= actual_num <= max_val:
                    similarity = 1.0
                else:
                    similarity = 0.0
                    if actual_num < min_val:
                        violations.append(f"Value {actual_num} is below minimum {min_val}")
                    else:
                        violations.append(f"Value {actual_num} is above maximum {max_val}")
            else:
                violations.append("Invalid range specification")
                
        except (ValueError, TypeError):
            violations.append(f"Cannot convert '{actual_value}' to numeric value")
            similarity = 0.0
        
        return {
            "similarity_score": similarity,
            "violations": violations,
            "context": {"check_type": "range_check", "actual_numeric": actual_num if 'actual_num' in locals() else None}
        }
    
    async def _validate_content_analysis(self, standard: BrandStandard, actual_value: Any) -> Dict[str, Any]:
        """Analyze content for brand compliance"""
        content = str(actual_value).lower()
        rules = standard.validation_rules
        
        violations = []
        total_checks = 0
        passed_checks = 0
        
        # Required phrases
        if 'required_phrases' in rules:
            for phrase in rules['required_phrases']:
                total_checks += 1
                if phrase.lower() in content:
                    passed_checks += 1
                else:
                    violations.append(f"Missing required phrase: '{phrase}'")
        
        # Forbidden phrases
        if 'forbidden_phrases' in rules:
            for phrase in rules['forbidden_phrases']:
                total_checks += 1
                if phrase.lower() not in content:
                    passed_checks += 1
                else:
                    violations.append(f"Contains forbidden phrase: '{phrase}'")
        
        # Tone analysis (simplified)
        if 'tone_requirements' in rules:
            tone_rules = rules['tone_requirements']
            total_checks += len(tone_rules)
            
            for tone_rule, requirements in tone_rules.items():
                if self._check_tone_compliance(content, requirements):
                    passed_checks += 1
                else:
                    violations.append(f"Does not meet {tone_rule} tone requirements")
        
        # Brand terminology
        if 'brand_terms' in rules:
            brand_terms = rules['brand_terms']
            for term_category, terms in brand_terms.items():
                total_checks += 1
                if any(term.lower() in content for term in terms):
                    passed_checks += 1
                else:
                    violations.append(f"Missing brand terminology from category: {term_category}")
        
        similarity = passed_checks / total_checks if total_checks > 0 else 1.0
        
        return {
            "similarity_score": similarity,
            "violations": violations,
            "context": {
                "check_type": "content_analysis",
                "total_checks": total_checks,
                "passed_checks": passed_checks
            }
        }
    
    async def _validate_template(self, standard: BrandStandard, actual_value: Any) -> Dict[str, Any]:
        """Validate against template structure"""
        template = standard.expected_value
        content = actual_value
        
        violations = []
        similarity = 0.0
        
        if isinstance(template, dict) and isinstance(content, dict):
            # Validate dictionary structure
            total_fields = len(template)
            matching_fields = 0
            
            for key, expected_structure in template.items():
                if key in content:
                    if self._validate_field_structure(content[key], expected_structure):
                        matching_fields += 1
                    else:
                        violations.append(f"Field '{key}' structure mismatch")
                else:
                    violations.append(f"Missing required field: '{key}'")
            
            similarity = matching_fields / total_fields if total_fields > 0 else 1.0
            
        else:
            violations.append("Template validation requires dictionary structures")
        
        return {
            "similarity_score": similarity,
            "violations": violations,
            "context": {"check_type": "template_validation"}
        }
    
    def _compare_dicts(self, expected: Dict, actual: Dict) -> List[str]:
        """Compare two dictionaries and return differences"""
        violations = []
        
        for key, value in expected.items():
            if key not in actual:
                violations.append(f"Missing key: '{key}'")
            elif actual[key] != value:
                violations.append(f"Key '{key}': expected '{value}', got '{actual[key]}'")
        
        for key in actual:
            if key not in expected:
                violations.append(f"Unexpected key: '{key}'")
        
        return violations
    
    def _compare_lists(self, expected: List, actual: List) -> List[str]:
        """Compare two lists and return differences"""
        violations = []
        
        if len(expected) != len(actual):
            violations.append(f"Length mismatch: expected {len(expected)}, got {len(actual)}")
        
        for i, (exp_item, act_item) in enumerate(zip(expected, actual)):
            if exp_item != act_item:
                violations.append(f"Item {i}: expected '{exp_item}', got '{act_item}'")
        
        return violations
    
    def _check_tone_compliance(self, content: str, requirements: Dict) -> bool:
        """Check if content meets tone requirements"""
        # Simplified tone analysis
        content_lower = content.lower()
        
        # Check for professional language
        if requirements.get('professional', False):
            unprofessional_words = ['yo', 'hey', 'sup', 'dude']
            if any(word in content_lower for word in unprofessional_words):
                return False
        
        # Check for friendly language
        if requirements.get('friendly', False):
            friendly_indicators = ['please', 'thank you', 'welcome', 'happy to help']
            if not any(phrase in content_lower for phrase in friendly_indicators):
                return False
        
        # Check for clarity
        if requirements.get('clear', False):
            # Simple clarity check - avoid overly complex sentences
            sentences = content.split('.')
            avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 0
            if avg_sentence_length > 25:  # Sentences too long
                return False
        
        return True
    
    def _validate_field_structure(self, actual_value: Any, expected_structure: Any) -> bool:
        """Validate individual field structure"""
        if isinstance(expected_structure, type):
            return isinstance(actual_value, expected_structure)
        elif isinstance(expected_structure, dict):
            if not isinstance(actual_value, dict):
                return False
            for key, structure in expected_structure.items():
                if key not in actual_value or not self._validate_field_structure(actual_value[key], structure):
                    return False
            return True
        elif isinstance(expected_structure, list):
            if not isinstance(actual_value, list):
                return False
            if expected_structure and actual_value:
                return self._validate_field_structure(actual_value[0], expected_structure[0])
            return True
        else:
            return actual_value == expected_structure
    
    def _determine_compliance_status(self, similarity_score: float, threshold: float) -> ComplianceStatus:
        """Determine compliance status based on similarity score"""
        if similarity_score >= threshold:
            return ComplianceStatus.COMPLIANT
        elif similarity_score >= threshold * 0.7:
            return ComplianceStatus.NEEDS_REVIEW
        else:
            return ComplianceStatus.NON_COMPLIANT

class AutoFixEngine:
    """Automatically fixes common brand compliance issues"""
    
    def __init__(self):
        self.fix_methods = {
            CheckType.EXACT_MATCH: self._fix_exact_match,
            CheckType.FUZZY_MATCH: self._fix_fuzzy_match,
            CheckType.PATTERN_MATCH: self._fix_pattern_match,
            CheckType.CONTENT_ANALYSIS: self._fix_content_analysis
        }
    
    async def apply_auto_fix(
        self, 
        standard: BrandStandard, 
        actual_value: Any, 
        violations: List[str]
    ) -> Tuple[Any, bool, List[str]]:
        """Apply automatic fix if possible"""
        
        if not standard.auto_fix:
            return actual_value, False, ["Auto-fix not enabled for this standard"]
        
        fix_method = self.fix_methods.get(standard.check_type)
        if not fix_method:
            return actual_value, False, ["Auto-fix not available for this check type"]
        
        try:
            fixed_value, success, fix_notes = await fix_method(standard, actual_value, violations)
            return fixed_value, success, fix_notes
            
        except Exception as e:
            logger.error(f"Error applying auto-fix: {str(e)}")
            return actual_value, False, [f"Auto-fix failed: {str(e)}"]
    
    async def _fix_exact_match(self, standard: BrandStandard, actual_value: Any, violations: List[str]) -> Tuple[Any, bool, List[str]]:
        """Fix exact match violations"""
        # For exact match, we can simply replace with expected value
        fixed_value = standard.expected_value
        return fixed_value, True, ["Replaced with exact expected value"]
    
    async def _fix_fuzzy_match(self, standard: BrandStandard, actual_value: Any, violations: List[str]) -> Tuple[Any, bool, List[str]]:
        """Fix fuzzy match violations"""
        expected = str(standard.expected_value)
        actual = str(actual_value)
        
        # Simple fix: correct common typos and formatting
        fixed_value = actual
        fix_notes = []
        
        # Fix common spacing issues
        if '  ' in fixed_value:
            fixed_value = ' '.join(fixed_value.split())
            fix_notes.append("Fixed multiple spaces")
        
        # Fix capitalization for proper nouns (brand names)
        brand_terms = standard.validation_rules.get('brand_terms', {})
        for category, terms in brand_terms.items():
            for term in terms:
                if term.lower() in fixed_value.lower():
                    fixed_value = re.sub(re.escape(term), term, fixed_value, flags=re.IGNORECASE)
                    fix_notes.append(f"Fixed capitalization of '{term}'")
        
        return fixed_value, len(fix_notes) > 0, fix_notes
    
    async def _fix_pattern_match(self, standard: BrandStandard, actual_value: Any, violations: List[str]) -> Tuple[Any, bool, List[str]]:
        """Fix pattern match violations"""
        # Limited auto-fix for pattern matches
        return actual_value, False, ["Pattern match auto-fix requires manual intervention"]
    
    async def _fix_content_analysis(self, standard: BrandStandard, actual_value: Any, violations: List[str]) -> Tuple[Any, bool, List[str]]:
        """Fix content analysis violations"""
        content = str(actual_value)
        fixed_content = content
        fix_notes = []
        
        rules = standard.validation_rules
        
        # Add missing required phrases
        if 'required_phrases' in rules:
            for phrase in rules['required_phrases']:
                if phrase.lower() not in fixed_content.lower():
                    fixed_content += f" {phrase}"
                    fix_notes.append(f"Added required phrase: '{phrase}'")
        
        # Remove forbidden phrases
        if 'forbidden_phrases' in rules:
            for phrase in rules['forbidden_phrases']:
                if phrase.lower() in fixed_content.lower():
                    pattern = re.compile(re.escape(phrase), re.IGNORECASE)
                    fixed_content = pattern.sub('', fixed_content)
                    fix_notes.append(f"Removed forbidden phrase: '{phrase}'")
        
        # Clean up extra spaces
        fixed_content = ' '.join(fixed_content.split())
        
        return fixed_content, len(fix_notes) > 0, fix_notes

class ComplianceMonitor:
    """Monitors compliance in real-time and generates alerts"""
    
    def __init__(self):
        self.alert_handlers = {
            ViolationSeverity.CRITICAL: self._handle_critical_alert,
            ViolationSeverity.HIGH: self._handle_high_alert,
            ViolationSeverity.MEDIUM: self._handle_medium_alert,
            ViolationSeverity.LOW: self._handle_low_alert
        }
    
    async def process_compliance_check(self, check: ComplianceCheck, standard: BrandStandard) -> Optional[ViolationAlert]:
        """Process compliance check and generate alert if needed"""
        
        if check.status == ComplianceStatus.COMPLIANT:
            return None
        
        # Create violation alert
        alert = ViolationAlert(
            id=f"alert_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{check.id}",
            check_id=check.id,
            standard_id=standard.id,
            location_id=check.location_id,
            severity=standard.severity,
            title=f"Brand Compliance Violation: {standard.name}",
            description=self._generate_alert_description(check, standard),
            recommended_action=self._generate_recommended_action(check, standard),
            deadline=self._calculate_deadline(standard.severity),
            assigned_to=self._assign_alert(check.location_id, standard.severity),
            status="open",
            created_at=datetime.now()
        )
        
        # Handle alert based on severity
        await self._dispatch_alert(alert)
        
        return alert
    
    def _generate_alert_description(self, check: ComplianceCheck, standard: BrandStandard) -> str:
        """Generate detailed alert description"""
        description = f"Compliance violation detected for '{standard.name}' at location {check.location_id}.\n\n"
        description += f"Similarity Score: {check.similarity_score:.1%}\n"
        description += f"Expected: {standard.expected_value}\n"
        description += f"Actual: {check.actual_value}\n\n"
        
        if check.violation_details:
            description += "Specific Issues:\n"
            for i, violation in enumerate(check.violation_details, 1):
                description += f"{i}. {violation}\n"
        
        return description
    
    def _generate_recommended_action(self, check: ComplianceCheck, standard: BrandStandard) -> str:
        """Generate recommended action for fixing violation"""
        if standard.auto_fix:
            return "Auto-fix is available for this violation. Review and apply the suggested changes."
        
        action_templates = {
            ComplianceCategory.VOICE_SCRIPT: "Review and update voice scripts to match brand standards. Train staff on correct scripts.",
            ComplianceCategory.MENU_CONTENT: "Update menu content to reflect current brand guidelines and approved descriptions.",
            ComplianceCategory.PRICING: "Verify pricing matches approved pricing strategy. Update POS system if needed.",
            ComplianceCategory.PROMOTIONAL: "Ensure promotional content follows brand messaging guidelines and legal requirements.",
            ComplianceCategory.CUSTOMER_SERVICE: "Review customer service protocols and retrain staff on brand standards.",
            ComplianceCategory.OPERATIONAL: "Update operational procedures to align with brand standards.",
            ComplianceCategory.VISUAL_BRAND: "Review visual elements and ensure compliance with brand identity guidelines.",
            ComplianceCategory.REGULATORY: "Address regulatory compliance issues immediately. Consult legal team if needed."
        }
        
        return action_templates.get(standard.category, "Review the violation and take appropriate corrective action.")
    
    def _calculate_deadline(self, severity: ViolationSeverity) -> datetime:
        """Calculate resolution deadline based on severity"""
        deadline_hours = {
            ViolationSeverity.CRITICAL: 2,     # 2 hours
            ViolationSeverity.HIGH: 24,       # 1 day
            ViolationSeverity.MEDIUM: 72,     # 3 days
            ViolationSeverity.LOW: 168,       # 1 week
            ViolationSeverity.INFORMATIONAL: 720  # 30 days
        }
        
        hours = deadline_hours.get(severity, 72)
        return datetime.now() + timedelta(hours=hours)
    
    def _assign_alert(self, location_id: str, severity: ViolationSeverity) -> str:
        """Assign alert to appropriate person based on severity and location"""
        if severity in [ViolationSeverity.CRITICAL, ViolationSeverity.HIGH]:
            return f"manager_{location_id}"
        elif severity == ViolationSeverity.MEDIUM:
            return f"supervisor_{location_id}"
        else:
            return f"staff_{location_id}"
    
    async def _dispatch_alert(self, alert: ViolationAlert):
        """Dispatch alert through appropriate channels"""
        handler = self.alert_handlers.get(alert.severity)
        if handler:
            await handler(alert)
    
    async def _handle_critical_alert(self, alert: ViolationAlert):
        """Handle critical severity alerts"""
        logger.critical(f"CRITICAL ALERT: {alert.title} - Location: {alert.location_id}")
        # In real implementation: Send SMS, email, push notification
        # Escalate to regional manager immediately
    
    async def _handle_high_alert(self, alert: ViolationAlert):
        """Handle high severity alerts"""
        logger.error(f"HIGH ALERT: {alert.title} - Location: {alert.location_id}")
        # In real implementation: Send email, create ticket
        # Notify location manager
    
    async def _handle_medium_alert(self, alert: ViolationAlert):
        """Handle medium severity alerts"""
        logger.warning(f"MEDIUM ALERT: {alert.title} - Location: {alert.location_id}")
        # In real implementation: Create ticket, notify supervisor
    
    async def _handle_low_alert(self, alert: ViolationAlert):
        """Handle low severity alerts"""
        logger.info(f"LOW ALERT: {alert.title} - Location: {alert.location_id}")
        # In real implementation: Add to daily report

class BrandConsistencyEngine:
    """Main brand consistency engine coordinator"""
    
    def __init__(self, db_path: str = "brand_consistency.db"):
        self.db_path = db_path
        self.validator = BrandStandardValidator()
        self.auto_fix = AutoFixEngine()
        self.monitor = ComplianceMonitor()
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS brand_standards (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    category TEXT,
                    check_type TEXT,
                    expected_value TEXT,
                    tolerance REAL,
                    severity TEXT,
                    auto_fix BOOLEAN,
                    validation_rules TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    is_active BOOLEAN DEFAULT 1
                );
                
                CREATE TABLE IF NOT EXISTS compliance_checks (
                    id TEXT PRIMARY KEY,
                    standard_id TEXT,
                    location_id TEXT,
                    actual_value TEXT,
                    expected_value TEXT,
                    status TEXT,
                    similarity_score REAL,
                    violation_details TEXT,
                    auto_fix_applied BOOLEAN,
                    checked_at TEXT,
                    checked_by TEXT,
                    context TEXT,
                    FOREIGN KEY (standard_id) REFERENCES brand_standards (id)
                );
                
                CREATE TABLE IF NOT EXISTS violation_alerts (
                    id TEXT PRIMARY KEY,
                    check_id TEXT,
                    standard_id TEXT,
                    location_id TEXT,
                    severity TEXT,
                    title TEXT,
                    description TEXT,
                    recommended_action TEXT,
                    deadline TEXT,
                    assigned_to TEXT,
                    status TEXT,
                    created_at TEXT,
                    resolved_at TEXT,
                    FOREIGN KEY (check_id) REFERENCES compliance_checks (id)
                );
                
                CREATE TABLE IF NOT EXISTS compliance_reports (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    location_ids TEXT,
                    report_period TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    overall_score REAL,
                    category_scores TEXT,
                    violations_summary TEXT,
                    recommendations TEXT,
                    generated_at TEXT
                );
                
                CREATE INDEX IF NOT EXISTS idx_checks_standard ON compliance_checks(standard_id);
                CREATE INDEX IF NOT EXISTS idx_checks_location ON compliance_checks(location_id);
                CREATE INDEX IF NOT EXISTS idx_alerts_location ON violation_alerts(location_id);
                CREATE INDEX IF NOT EXISTS idx_alerts_severity ON violation_alerts(severity);
            """)
    
    async def add_brand_standard(self, standard: BrandStandard) -> bool:
        """Add brand standard definition"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO brand_standards 
                    (id, name, description, category, check_type, expected_value, tolerance,
                     severity, auto_fix, validation_rules, created_at, updated_at, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    standard.id, standard.name, standard.description, standard.category.value,
                    standard.check_type.value, json.dumps(standard.expected_value), standard.tolerance,
                    standard.severity.value, standard.auto_fix, json.dumps(standard.validation_rules),
                    standard.created_at.isoformat(), standard.updated_at.isoformat(), standard.is_active
                ))
            logger.info(f"Added brand standard: {standard.name}")
            return True
        except Exception as e:
            logger.error(f"Error adding brand standard: {str(e)}")
            return False
    
    async def check_compliance(self, standard_id: str, actual_value: Any, location_id: str) -> ComplianceCheck:
        """Check compliance against specific brand standard"""
        try:
            # Get brand standard
            standard = await self.get_brand_standard(standard_id)
            if not standard:
                raise ValueError(f"Brand standard not found: {standard_id}")
            
            # Validate against standard
            check = await self.validator.validate_standard(standard, actual_value, location_id)
            
            # Apply auto-fix if needed and enabled
            if check.status != ComplianceStatus.COMPLIANT and standard.auto_fix:
                fixed_value, fix_applied, fix_notes = await self.auto_fix.apply_auto_fix(
                    standard, actual_value, check.violation_details
                )
                
                if fix_applied:
                    check.auto_fix_applied = True
                    check.context['auto_fix_notes'] = fix_notes
                    # Re-validate with fixed value
                    fixed_check = await self.validator.validate_standard(standard, fixed_value, location_id)
                    if fixed_check.status == ComplianceStatus.COMPLIANT:
                        check = fixed_check
                        check.auto_fix_applied = True
                        check.context['auto_fix_notes'] = fix_notes
            
            # Record check
            await self.record_compliance_check(check)
            
            # Generate alert if needed
            if check.status != ComplianceStatus.COMPLIANT:
                alert = await self.monitor.process_compliance_check(check, standard)
                if alert:
                    await self.record_violation_alert(alert)
            
            return check
            
        except Exception as e:
            logger.error(f"Error checking compliance: {str(e)}")
            raise
    
    async def check_all_standards(self, location_data: Dict[str, Any], location_id: str) -> List[ComplianceCheck]:
        """Check compliance against all active brand standards"""
        standards = await self.get_brand_standards()
        checks = []
        
        for standard in standards:
            if not standard.is_active:
                continue
            
            # Extract relevant data for this standard
            actual_value = self._extract_relevant_data(location_data, standard)
            if actual_value is not None:
                try:
                    check = await self.check_compliance(standard.id, actual_value, location_id)
                    checks.append(check)
                except Exception as e:
                    logger.error(f"Error checking standard {standard.id}: {str(e)}")
        
        return checks
    
    def _extract_relevant_data(self, location_data: Dict[str, Any], standard: BrandStandard) -> Any:
        """Extract relevant data from location data based on standard category"""
        category_mappings = {
            ComplianceCategory.VOICE_SCRIPT: "voice_scripts",
            ComplianceCategory.MENU_CONTENT: "menu_items",
            ComplianceCategory.PRICING: "pricing",
            ComplianceCategory.PROMOTIONAL: "promotions",
            ComplianceCategory.CUSTOMER_SERVICE: "service_protocols",
            ComplianceCategory.OPERATIONAL: "operations",
            ComplianceCategory.VISUAL_BRAND: "visual_elements",
            ComplianceCategory.REGULATORY: "regulatory_info"
        }
        
        data_key = category_mappings.get(standard.category)
        if data_key and data_key in location_data:
            data = location_data[data_key]
            
            # Further extract based on standard ID
            if isinstance(data, dict) and standard.id in data:
                return data[standard.id]
            elif isinstance(data, list):
                # For lists, find item matching standard
                for item in data:
                    if isinstance(item, dict) and item.get('id') == standard.id:
                        return item.get('content', item)
            else:
                return data
        
        return None
    
    async def get_brand_standard(self, standard_id: str) -> Optional[BrandStandard]:
        """Get brand standard by ID"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT * FROM brand_standards WHERE id = ? AND is_active = 1", (standard_id,))
                row = cursor.fetchone()
                
                if row:
                    return BrandStandard(
                        id=row[0],
                        name=row[1],
                        description=row[2],
                        category=ComplianceCategory(row[3]),
                        check_type=CheckType(row[4]),
                        expected_value=json.loads(row[5]) if row[5] else "",
                        tolerance=row[6],
                        severity=ViolationSeverity(row[7]),
                        auto_fix=bool(row[8]),
                        validation_rules=json.loads(row[9]) if row[9] else {},
                        created_at=datetime.fromisoformat(row[10]),
                        updated_at=datetime.fromisoformat(row[11]),
                        is_active=bool(row[12])
                    )
                return None
        except Exception as e:
            logger.error(f"Error getting brand standard: {str(e)}")
            return None
    
    async def get_brand_standards(self, category: Optional[ComplianceCategory] = None) -> List[BrandStandard]:
        """Get all brand standards, optionally filtered by category"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if category:
                    cursor = conn.execute(
                        "SELECT * FROM brand_standards WHERE category = ? AND is_active = 1",
                        (category.value,)
                    )
                else:
                    cursor = conn.execute("SELECT * FROM brand_standards WHERE is_active = 1")
                
                standards = []
                for row in cursor.fetchall():
                    standards.append(BrandStandard(
                        id=row[0],
                        name=row[1],
                        description=row[2],
                        category=ComplianceCategory(row[3]),
                        check_type=CheckType(row[4]),
                        expected_value=json.loads(row[5]) if row[5] else "",
                        tolerance=row[6],
                        severity=ViolationSeverity(row[7]),
                        auto_fix=bool(row[8]),
                        validation_rules=json.loads(row[9]) if row[9] else {},
                        created_at=datetime.fromisoformat(row[10]),
                        updated_at=datetime.fromisoformat(row[11]),
                        is_active=bool(row[12])
                    ))
                
                return standards
        except Exception as e:
            logger.error(f"Error getting brand standards: {str(e)}")
            return []
    
    async def record_compliance_check(self, check: ComplianceCheck) -> bool:
        """Record compliance check result"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO compliance_checks 
                    (id, standard_id, location_id, actual_value, expected_value, status,
                     similarity_score, violation_details, auto_fix_applied, checked_at,
                     checked_by, context)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    check.id, check.standard_id, check.location_id,
                    json.dumps(check.actual_value), json.dumps(check.expected_value),
                    check.status.value, check.similarity_score, json.dumps(check.violation_details),
                    check.auto_fix_applied, check.checked_at.isoformat(),
                    check.checked_by, json.dumps(check.context)
                ))
            return True
        except Exception as e:
            logger.error(f"Error recording compliance check: {str(e)}")
            return False
    
    async def record_violation_alert(self, alert: ViolationAlert) -> bool:
        """Record violation alert"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO violation_alerts 
                    (id, check_id, standard_id, location_id, severity, title, description,
                     recommended_action, deadline, assigned_to, status, created_at, resolved_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    alert.id, alert.check_id, alert.standard_id, alert.location_id,
                    alert.severity.value, alert.title, alert.description,
                    alert.recommended_action, alert.deadline.isoformat(),
                    alert.assigned_to, alert.status, alert.created_at.isoformat(),
                    alert.resolved_at.isoformat() if alert.resolved_at else None
                ))
            return True
        except Exception as e:
            logger.error(f"Error recording violation alert: {str(e)}")
            return False
    
    async def generate_compliance_report(
        self, 
        location_ids: List[str], 
        start_date: datetime, 
        end_date: datetime
    ) -> ComplianceReport:
        """Generate compliance report for specified locations and time period"""
        try:
            # Get compliance checks for the period
            checks = await self.get_compliance_checks(location_ids, start_date, end_date)
            
            # Calculate overall score
            if checks:
                total_score = sum(check.similarity_score for check in checks)
                overall_score = total_score / len(checks)
            else:
                overall_score = 1.0
            
            # Calculate category scores
            category_scores = {}
            category_checks = {}
            
            for check in checks:
                standard = await self.get_brand_standard(check.standard_id)
                if standard:
                    category = standard.category.value
                    if category not in category_checks:
                        category_checks[category] = []
                    category_checks[category].append(check.similarity_score)
            
            for category, scores in category_checks.items():
                category_scores[category] = sum(scores) / len(scores) if scores else 1.0
            
            # Count violations by severity
            violations_summary = {}
            for check in checks:
                if check.status != ComplianceStatus.COMPLIANT:
                    standard = await self.get_brand_standard(check.standard_id)
                    if standard:
                        severity = standard.severity.value
                        violations_summary[severity] = violations_summary.get(severity, 0) + 1
            
            # Generate recommendations
            recommendations = await self._generate_compliance_recommendations(checks)
            
            report = ComplianceReport(
                id=f"compliance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                title=f"Brand Compliance Report - {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
                location_ids=location_ids,
                report_period=f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
                start_date=start_date,
                end_date=end_date,
                overall_score=overall_score,
                category_scores=category_scores,
                violations_summary=violations_summary,
                recommendations=recommendations,
                generated_at=datetime.now()
            )
            
            # Save report
            await self.save_compliance_report(report)
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating compliance report: {str(e)}")
            raise
    
    async def get_compliance_checks(
        self, 
        location_ids: List[str], 
        start_date: datetime, 
        end_date: datetime
    ) -> List[ComplianceCheck]:
        """Get compliance checks for specified locations and time period"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                placeholders = ','.join('?' for _ in location_ids)
                query = f"""
                    SELECT * FROM compliance_checks 
                    WHERE location_id IN ({placeholders})
                    AND checked_at BETWEEN ? AND ?
                    ORDER BY checked_at DESC
                """
                
                params = location_ids + [start_date.isoformat(), end_date.isoformat()]
                cursor = conn.execute(query, params)
                
                checks = []
                for row in cursor.fetchall():
                    checks.append(ComplianceCheck(
                        id=row[0],
                        standard_id=row[1],
                        location_id=row[2],
                        actual_value=json.loads(row[3]) if row[3] else "",
                        expected_value=json.loads(row[4]) if row[4] else "",
                        status=ComplianceStatus(row[5]),
                        similarity_score=row[6],
                        violation_details=json.loads(row[7]) if row[7] else [],
                        auto_fix_applied=bool(row[8]),
                        checked_at=datetime.fromisoformat(row[9]),
                        checked_by=row[10],
                        context=json.loads(row[11]) if row[11] else {}
                    ))
                
                return checks
        except Exception as e:
            logger.error(f"Error getting compliance checks: {str(e)}")
            return []
    
    async def _generate_compliance_recommendations(self, checks: List[ComplianceCheck]) -> List[str]:
        """Generate recommendations based on compliance checks"""
        recommendations = []
        
        # Analyze patterns in violations
        violation_counts = {}
        auto_fix_opportunities = 0
        
        for check in checks:
            if check.status != ComplianceStatus.COMPLIANT:
                standard_id = check.standard_id
                violation_counts[standard_id] = violation_counts.get(standard_id, 0) + 1
                
                if not check.auto_fix_applied:
                    standard = await self.get_brand_standard(standard_id)
                    if standard and standard.auto_fix:
                        auto_fix_opportunities += 1
        
        # Top violation sources
        if violation_counts:
            top_violations = sorted(violation_counts.items(), key=lambda x: x[1], reverse=True)[:3]
            recommendations.append(
                f"Focus on the most common violations: {', '.join(f'{std_id} ({count} violations)' for std_id, count in top_violations)}"
            )
        
        # Auto-fix opportunities
        if auto_fix_opportunities > 0:
            recommendations.append(
                f"Enable auto-fix for {auto_fix_opportunities} violations to improve efficiency"
            )
        
        # Overall score recommendations
        if checks:
            avg_score = sum(check.similarity_score for check in checks) / len(checks)
            if avg_score < 0.8:
                recommendations.append("Overall compliance score is below target. Implement comprehensive staff training.")
            elif avg_score > 0.95:
                recommendations.append("Excellent compliance score. Share best practices across other locations.")
        
        return recommendations
    
    async def save_compliance_report(self, report: ComplianceReport) -> bool:
        """Save compliance report to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO compliance_reports 
                    (id, title, location_ids, report_period, start_date, end_date,
                     overall_score, category_scores, violations_summary, recommendations, generated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    report.id, report.title, json.dumps(report.location_ids),
                    report.report_period, report.start_date.isoformat(), report.end_date.isoformat(),
                    report.overall_score, json.dumps(report.category_scores),
                    json.dumps(report.violations_summary), json.dumps(report.recommendations),
                    report.generated_at.isoformat()
                ))
            return True
        except Exception as e:
            logger.error(f"Error saving compliance report: {str(e)}")
            return False

# Demo and Testing Functions
async def demo_brand_consistency():
    """Demonstrate the brand consistency engine"""
    print("🎯 Brand Consistency Engine Demo")
    print("=" * 50)
    
    # Initialize system
    engine = BrandConsistencyEngine("demo_brand_consistency.db")
    
    # 1. Add sample brand standards
    print("\n1. Adding Brand Standards...")
    
    sample_standards = [
        BrandStandard(
            id="greeting_script",
            name="Greeting Script Compliance",
            description="Standard greeting script for voice orders",
            category=ComplianceCategory.VOICE_SCRIPT,
            check_type=CheckType.FUZZY_MATCH,
            expected_value="Hello! Welcome to our restaurant. I'm here to help you place your order. What can I get started for you today?",
            tolerance=0.85,
            severity=ViolationSeverity.HIGH,
            auto_fix=True,
            validation_rules={
                "required_phrases": ["Welcome", "help you", "order"],
                "tone_requirements": {"friendly": True, "professional": True}
            },
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        BrandStandard(
            id="menu_description_format",
            name="Menu Item Description Format",
            description="Standardized format for menu item descriptions",
            category=ComplianceCategory.MENU_CONTENT,
            check_type=CheckType.TEMPLATE_VALIDATION,
            expected_value={
                "name": "string",
                "description": "string",
                "price": "float",
                "allergens": "list",
                "nutrition_info": "dict"
            },
            tolerance=1.0,
            severity=ViolationSeverity.MEDIUM,
            auto_fix=False,
            validation_rules={"required_fields": ["name", "description", "price"]},
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        BrandStandard(
            id="promotional_language",
            name="Promotional Language Standards",
            description="Approved language for promotional content",
            category=ComplianceCategory.PROMOTIONAL,
            check_type=CheckType.CONTENT_ANALYSIS,
            expected_value="Brand-compliant promotional content",
            tolerance=0.9,
            severity=ViolationSeverity.MEDIUM,
            auto_fix=True,
            validation_rules={
                "required_phrases": ["limited time", "while supplies last"],
                "forbidden_phrases": ["best ever", "amazing deal", "unbelievable"],
                "brand_terms": {
                    "quality": ["fresh", "premium", "quality"]
                }
            },
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        BrandStandard(
            id="price_range_check",
            name="Price Range Validation",
            description="Validate menu prices are within approved ranges",
            category=ComplianceCategory.PRICING,
            check_type=CheckType.RANGE_CHECK,
            expected_value={"min": 5.99, "max": 24.99},
            tolerance=1.0,
            severity=ViolationSeverity.HIGH,
            auto_fix=False,
            validation_rules={},
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    ]
    
    for standard in sample_standards:
        success = await engine.add_brand_standard(standard)
        print(f"   ✅ Added: {standard.name} - {success}")
    
    # 2. Test compliance checks
    print("\n2. Testing Compliance Checks...")
    
    # Test voice script compliance
    test_scripts = [
        "Hi there! Welcome to our restaurant. I'm here to help you place your order. What can I get started for you today?",  # Good
        "Hey! What do you want?",  # Bad
        "Hello! Welcome to our restaurant. How may I assist you with your order today?"  # Slightly different
    ]
    
    for i, script in enumerate(test_scripts, 1):
        check = await engine.check_compliance("greeting_script", script, f"location_{i}")
        print(f"   Script {i}: {check.status.value} ({check.similarity_score:.1%})")
        if check.violation_details:
            print(f"     Issues: {', '.join(check.violation_details[:2])}")
        if check.auto_fix_applied:
            print(f"     Auto-fix applied: {check.context.get('auto_fix_notes', [])}")
    
    # Test menu format compliance
    test_menus = [
        {
            "name": "Classic Burger",
            "description": "Juicy beef patty with fresh lettuce and tomato",
            "price": 12.99,
            "allergens": ["gluten", "dairy"],
            "nutrition_info": {"calories": 520, "protein": 25}
        },  # Good
        {
            "name": "Veggie Wrap",
            "price": 9.99
        },  # Missing fields
        {
            "name": "Premium Steak",
            "description": "The best ever amazing steak deal",
            "price": 18.99,
            "allergens": []
        }  # Has forbidden phrases
    ]
    
    for i, menu_item in enumerate(test_menus, 1):
        check = await engine.check_compliance("menu_description_format", menu_item, f"location_{i}")
        print(f"   Menu {i}: {check.status.value} ({check.similarity_score:.1%})")
        if check.violation_details:
            print(f"     Issues: {', '.join(check.violation_details[:2])}")
    
    # Test promotional content
    promo_content = "Get our amazing deal - the best ever burger while supplies last!"
    check = await engine.check_compliance("promotional_language", promo_content, "location_1")
    print(f"   Promo: {check.status.value} ({check.similarity_score:.1%})")
    if check.auto_fix_applied:
        print(f"     Auto-fix applied")
    
    # Test price validation
    test_prices = [15.99, 3.99, 29.99]  # Valid, too low, too high
    for i, price in enumerate(test_prices, 1):
        check = await engine.check_compliance("price_range_check", price, f"location_{i}")
        print(f"   Price ${price}: {check.status.value}")
    
    # 3. Comprehensive location check
    print("\n3. Comprehensive Location Compliance Check...")
    
    location_data = {
        "voice_scripts": {
            "greeting_script": "Hello! Welcome to our restaurant. I'm here to help you place your order. What can I get started for you?"
        },
        "menu_items": {
            "menu_description_format": {
                "name": "Deluxe Burger",
                "description": "Premium beef with fresh ingredients",
                "price": 14.99,
                "allergens": ["gluten"]
            }
        },
        "promotions": {
            "promotional_language": "Limited time offer - fresh premium burger while supplies last!"
        },
        "pricing": {
            "price_range_check": 16.99
        }
    }
    
    all_checks = await engine.check_all_standards(location_data, "location_comprehensive")
    
    compliant_count = sum(1 for check in all_checks if check.status == ComplianceStatus.COMPLIANT)
    print(f"   ✅ Compliant Standards: {compliant_count}/{len(all_checks)}")
    print(f"   ⚠️ Non-Compliant: {len(all_checks) - compliant_count}")
    
    # 4. Generate compliance report
    print("\n4. Generating Compliance Report...")
    
    start_date = datetime.now() - timedelta(days=7)
    end_date = datetime.now()
    
    report = await engine.generate_compliance_report(
        location_ids=["location_1", "location_2", "location_3", "location_comprehensive"],
        start_date=start_date,
        end_date=end_date
    )
    
    print(f"   📊 Report: {report.title}")
    print(f"   🎯 Overall Score: {report.overall_score:.1%}")
    print(f"   📋 Categories Analyzed: {len(report.category_scores)}")
    
    if report.violations_summary:
        print(f"   ⚠️ Violations by Severity:")
        for severity, count in report.violations_summary.items():
            print(f"      {severity.title()}: {count}")
    
    print(f"   💡 Recommendations ({len(report.recommendations)}):")
    for i, rec in enumerate(report.recommendations[:3], 1):
        print(f"      {i}. {rec}")
    
    # 5. Display category performance
    print("\n5. Category Performance Analysis...")
    
    for category, score in report.category_scores.items():
        status = "✅" if score > 0.9 else "⚠️" if score > 0.7 else "❌"
        print(f"   {status} {category.replace('_', ' ').title()}: {score:.1%}")
    
    print("\n🎯 Brand Consistency Demo Complete!")
    print("   Features Demonstrated:")
    print("   ✅ Brand Standard Management")
    print("   ✅ Multi-Type Compliance Checking")
    print("   ✅ Automated Violation Detection")
    print("   ✅ Auto-Fix Capabilities")
    print("   ✅ Real-time Alert Generation")
    print("   ✅ Comprehensive Reporting")

if __name__ == "__main__":
    asyncio.run(demo_brand_consistency())