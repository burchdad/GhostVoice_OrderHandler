"""
Staff Training System for GhostVoice
Interactive training modules, progress tracking, and competency validation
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
import random

logger = logging.getLogger(__name__)

# ================================
# TRAINING DATA MODELS
# ================================

class TrainingModuleType(Enum):
    ORIENTATION = "orientation"
    VOICE_SYSTEM_BASICS = "voice_system_basics"
    ORDER_MANAGEMENT = "order_management"
    CUSTOMER_SERVICE = "customer_service"
    TROUBLESHOOTING = "troubleshooting"
    ADVANCED_FEATURES = "advanced_features"
    SAFETY_PROTOCOLS = "safety_protocols"
    CERTIFICATION = "certification"

class QuestionType(Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    SCENARIO = "scenario"
    PRACTICAL = "practical"
    VIDEO_RESPONSE = "video_response"

class TrainingStatus(Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"

class CompetencyLevel(Enum):
    NOVICE = "novice"
    BASIC = "basic"
    PROFICIENT = "proficient"
    ADVANCED = "advanced"
    EXPERT = "expert"

@dataclass
class TrainingQuestion:
    """Individual training question"""
    question_id: str
    question_type: QuestionType
    question_text: str
    options: List[str] = field(default_factory=list)  # For multiple choice
    correct_answer: str = ""
    explanation: str = ""
    points: int = 1
    time_limit_seconds: int = 60
    difficulty_level: str = "basic"
    tags: List[str] = field(default_factory=list)

@dataclass
class TrainingModule:
    """Training module containing lessons and assessments"""
    module_id: str
    title: str
    description: str
    module_type: TrainingModuleType
    
    # Content
    lessons: List[Dict[str, Any]] = field(default_factory=list)
    questions: List[TrainingQuestion] = field(default_factory=list)
    practical_exercises: List[Dict[str, Any]] = field(default_factory=list)
    
    # Requirements
    prerequisites: List[str] = field(default_factory=list)  # module_ids
    estimated_duration_minutes: int = 30
    passing_score: int = 80  # percentage
    max_attempts: int = 3
    
    # Metadata
    created_by: str = "system"
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    version: str = "1.0"
    is_active: bool = True

@dataclass
class TrainingAttempt:
    """Individual training attempt by a staff member"""
    attempt_id: str
    staff_id: str
    module_id: str
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    
    # Progress tracking
    current_lesson: int = 0
    current_question: int = 0
    answers: Dict[str, str] = field(default_factory=dict)  # question_id -> answer
    score: int = 0
    status: TrainingStatus = TrainingStatus.IN_PROGRESS
    
    # Performance metrics
    time_spent_seconds: int = 0
    hints_used: int = 0
    retries_used: int = 0
    
    # Feedback
    feedback: str = ""
    notes: str = ""

@dataclass
class StaffMember:
    """Staff member profile for training"""
    staff_id: str
    employee_id: str
    name: str
    email: str
    role: str
    location_id: str
    
    # Training progress
    completed_modules: List[str] = field(default_factory=list)
    current_competency_level: CompetencyLevel = CompetencyLevel.NOVICE
    certifications: List[str] = field(default_factory=list)
    
    # Performance metrics
    training_hours: float = 0.0
    average_score: float = 0.0
    last_training_date: Optional[datetime] = None
    
    # Employment details
    hire_date: datetime = field(default_factory=datetime.now)
    department: str = "operations"
    supervisor_id: Optional[str] = None
    is_active: bool = True

@dataclass
class TrainingPlan:
    """Customized training plan for staff member"""
    plan_id: str
    staff_id: str
    name: str
    
    # Plan structure
    required_modules: List[str] = field(default_factory=list)
    optional_modules: List[str] = field(default_factory=list)
    target_completion_date: Optional[datetime] = None
    
    # Progress tracking
    completion_percentage: float = 0.0
    modules_completed: int = 0
    total_modules: int = 0
    
    # Adaptive learning
    recommended_next_modules: List[str] = field(default_factory=list)
    difficulty_adjustment: str = "standard"  # easy, standard, challenging
    
    created_at: datetime = field(default_factory=datetime.now)
    created_by: str = "system"

# ================================
# TRAINING CONTENT MANAGER
# ================================

class TrainingContentManager:
    """Manage training modules and content"""
    
    def __init__(self):
        self.modules: Dict[str, TrainingModule] = {}
        self.question_bank: Dict[str, TrainingQuestion] = {}
        
    def create_orientation_module(self) -> TrainingModule:
        """Create comprehensive orientation module"""
        
        lessons = [
            {
                "lesson_id": "orientation_01",
                "title": "Welcome to GhostVoice",
                "content_type": "video",
                "content": "Introduction to the GhostVoice voice ordering system",
                "duration_minutes": 5,
                "key_points": [
                    "GhostVoice revolutionizes restaurant ordering",
                    "Voice technology improves customer experience",
                    "Staff role in supporting voice orders"
                ]
            },
            {
                "lesson_id": "orientation_02", 
                "title": "System Overview",
                "content_type": "interactive",
                "content": "Overview of all system components",
                "duration_minutes": 8,
                "key_points": [
                    "Voice processing pipeline",
                    "Order management system", 
                    "Staff dashboard interface",
                    "Customer interaction flow"
                ]
            },
            {
                "lesson_id": "orientation_03",
                "title": "Your Role & Responsibilities",
                "content_type": "text",
                "content": "Understanding your role in the voice ordering ecosystem",
                "duration_minutes": 7,
                "key_points": [
                    "Order monitoring and assistance",
                    "Quality assurance responsibilities",
                    "Customer service excellence",
                    "System maintenance awareness"
                ]
            }
        ]
        
        questions = [
            TrainingQuestion(
                question_id="orient_q1",
                question_type=QuestionType.MULTIPLE_CHOICE,
                question_text="What is the primary benefit of GhostVoice for customers?",
                options=[
                    "Faster ordering process",
                    "Lower prices",
                    "More menu options", 
                    "Better food quality"
                ],
                correct_answer="Faster ordering process",
                explanation="GhostVoice primarily speeds up the ordering process through voice automation",
                points=2
            ),
            TrainingQuestion(
                question_id="orient_q2",
                question_type=QuestionType.TRUE_FALSE,
                question_text="Staff should intervene immediately if they notice any voice order in progress.",
                options=["True", "False"],
                correct_answer="False", 
                explanation="Staff should only intervene when assistance is clearly needed or requested",
                points=3
            ),
            TrainingQuestion(
                question_id="orient_q3",
                question_type=QuestionType.SCENARIO,
                question_text="A customer approaches the counter while a voice order is in progress. What should you do?",
                options=[
                    "Tell them to wait until the voice order is complete",
                    "Greet them and let them know you'll assist them shortly",
                    "Interrupt the voice order to help the customer",
                    "Direct them to use the voice system instead"
                ],
                correct_answer="Greet them and let them know you'll assist them shortly",
                explanation="Always acknowledge customers promptly while managing multiple service channels",
                points=5
            )
        ]
        
        return TrainingModule(
            module_id="orientation_001",
            title="GhostVoice Orientation",
            description="Introduction to GhostVoice voice ordering system",
            module_type=TrainingModuleType.ORIENTATION,
            lessons=lessons,
            questions=questions,
            estimated_duration_minutes=45,
            passing_score=75
        )
    
    def create_voice_system_basics_module(self) -> TrainingModule:
        """Create voice system basics module"""
        
        lessons = [
            {
                "lesson_id": "voice_01",
                "title": "Voice Recognition Technology",
                "content_type": "interactive",
                "content": "How voice recognition works in restaurants",
                "duration_minutes": 10,
                "key_points": [
                    "Speech-to-text conversion",
                    "Natural language processing",
                    "Order interpretation",
                    "Confidence scoring"
                ]
            },
            {
                "lesson_id": "voice_02",
                "title": "Voice System Interface",
                "content_type": "hands_on",
                "content": "Navigating the voice system dashboard",
                "duration_minutes": 15,
                "key_points": [
                    "Real-time order monitoring",
                    "Voice confidence indicators",
                    "Intervention controls",
                    "Order modification tools"
                ]
            },
            {
                "lesson_id": "voice_03",
                "title": "Common Voice Challenges",
                "content_type": "video",
                "content": "Understanding and handling voice recognition issues",
                "duration_minutes": 12,
                "key_points": [
                    "Accent variations",
                    "Background noise",
                    "Speech clarity issues",
                    "Technical terminology"
                ]
            }
        ]
        
        questions = [
            TrainingQuestion(
                question_id="voice_q1",
                question_type=QuestionType.MULTIPLE_CHOICE,
                question_text="What does a low confidence score on a voice order indicate?",
                options=[
                    "The order is definitely wrong",
                    "The system is unsure about the interpretation",
                    "The customer is speaking too fast",
                    "The order should be canceled"
                ],
                correct_answer="The system is unsure about the interpretation",
                explanation="Low confidence scores indicate uncertainty and may require verification",
                points=3
            ),
            TrainingQuestion(
                question_id="voice_q2",
                question_type=QuestionType.PRACTICAL,
                question_text="Using the demo interface, show how you would verify an order with 65% confidence.",
                options=[],
                correct_answer="Use review and confirm function",
                explanation="Orders below 70% confidence should be reviewed and confirmed with customer",
                points=5
            )
        ]
        
        practical_exercises = [
            {
                "exercise_id": "voice_practical_01",
                "title": "Voice Order Monitoring",
                "description": "Monitor 5 simulated voice orders and identify which need intervention",
                "instructions": [
                    "Watch the voice order dashboard",
                    "Note confidence scores for each order",
                    "Flag orders requiring verification",
                    "Document your decisions"
                ],
                "success_criteria": "Correctly identify at least 4 out of 5 orders needing intervention"
            }
        ]
        
        return TrainingModule(
            module_id="voice_basics_001",
            title="Voice System Basics",
            description="Understanding voice recognition technology and interfaces",
            module_type=TrainingModuleType.VOICE_SYSTEM_BASICS,
            lessons=lessons,
            questions=questions,
            practical_exercises=practical_exercises,
            prerequisites=["orientation_001"],
            estimated_duration_minutes=60,
            passing_score=80
        )
    
    def create_customer_service_module(self) -> TrainingModule:
        """Create customer service excellence module"""
        
        lessons = [
            {
                "lesson_id": "service_01",
                "title": "Voice Order Customer Experience",
                "content_type": "video",
                "content": "Delivering excellent service during voice orders",
                "duration_minutes": 10,
                "key_points": [
                    "Seamless voice-to-human handoff",
                    "Managing customer expectations",
                    "Proactive communication",
                    "Problem resolution"
                ]
            },
            {
                "lesson_id": "service_02",
                "title": "Handling Voice Order Issues",
                "content_type": "scenario_based",
                "content": "Real-world problem-solving scenarios",
                "duration_minutes": 20,
                "key_points": [
                    "Voice recognition failures",
                    "Order modification requests",
                    "Payment processing issues",
                    "Customer frustration management"
                ]
            }
        ]
        
        questions = [
            TrainingQuestion(
                question_id="service_q1",
                question_type=QuestionType.SCENARIO,
                question_text="A customer says 'The voice thing isn't working right, it got my order wrong.' How do you respond?",
                options=[
                    "I'm sorry, but you'll need to start over with a new voice order",
                    "Let me help you fix that right away. What should your order be?",
                    "The voice system is usually accurate. Are you sure you spoke clearly?",
                    "Would you prefer to order manually instead?"
                ],
                correct_answer="Let me help you fix that right away. What should your order be?",
                explanation="Immediate assistance and problem-solving shows excellent customer service",
                points=5
            )
        ]
        
        return TrainingModule(
            module_id="customer_service_001",
            title="Customer Service Excellence",
            description="Providing outstanding service in voice ordering environment",
            module_type=TrainingModuleType.CUSTOMER_SERVICE,
            lessons=lessons,
            questions=questions,
            prerequisites=["orientation_001", "voice_basics_001"],
            estimated_duration_minutes=50,
            passing_score=85
        )
    
    def initialize_default_modules(self):
        """Initialize all default training modules"""
        
        # Create and store modules
        modules = [
            self.create_orientation_module(),
            self.create_voice_system_basics_module(),
            self.create_customer_service_module()
        ]
        
        for module in modules:
            self.modules[module.module_id] = module
            
            # Add questions to question bank
            for question in module.questions:
                self.question_bank[question.question_id] = question
        
        logger.info(f"Initialized {len(modules)} default training modules")

# ================================
# TRAINING PROGRESS TRACKER
# ================================

class TrainingProgressTracker:
    """Track individual staff training progress"""
    
    def __init__(self):
        self.staff_members: Dict[str, StaffMember] = {}
        self.training_attempts: Dict[str, List[TrainingAttempt]] = {}  # staff_id -> attempts
        self.training_plans: Dict[str, TrainingPlan] = {}  # staff_id -> plan
        
    def register_staff_member(self, staff: StaffMember):
        """Register new staff member"""
        self.staff_members[staff.staff_id] = staff
        self.training_attempts[staff.staff_id] = []
        
        # Create default training plan
        self._create_default_training_plan(staff.staff_id, staff.role)
        
        logger.info(f"Registered staff member: {staff.name} ({staff.staff_id})")
    
    def _create_default_training_plan(self, staff_id: str, role: str):
        """Create default training plan based on role"""
        
        # Role-based module requirements
        role_modules = {
            "manager": [
                "orientation_001", "voice_basics_001", "customer_service_001",
                "troubleshooting_001", "advanced_features_001"
            ],
            "cashier": [
                "orientation_001", "voice_basics_001", "customer_service_001"
            ],
            "kitchen": [
                "orientation_001", "order_management_001"
            ],
            "supervisor": [
                "orientation_001", "voice_basics_001", "customer_service_001",
                "troubleshooting_001"
            ]
        }
        
        required_modules = role_modules.get(role.lower(), ["orientation_001"])
        
        plan = TrainingPlan(
            plan_id=f"plan_{staff_id}_{int(time.time())}",
            staff_id=staff_id,
            name=f"Default {role.title()} Training Plan",
            required_modules=required_modules,
            target_completion_date=datetime.now() + timedelta(days=30),
            total_modules=len(required_modules)
        )
        
        self.training_plans[staff_id] = plan
    
    def start_module_attempt(self, staff_id: str, module_id: str) -> TrainingAttempt:
        """Start new training module attempt"""
        
        if staff_id not in self.staff_members:
            raise ValueError(f"Staff member {staff_id} not found")
        
        attempt = TrainingAttempt(
            attempt_id=f"attempt_{staff_id}_{module_id}_{int(time.time())}",
            staff_id=staff_id,
            module_id=module_id
        )
        
        self.training_attempts[staff_id].append(attempt)
        
        logger.info(f"Started training attempt: {attempt.attempt_id}")
        return attempt
    
    def submit_answer(self, attempt_id: str, question_id: str, answer: str) -> Dict[str, Any]:
        """Submit answer for training question"""
        
        # Find the attempt
        attempt = None
        for staff_attempts in self.training_attempts.values():
            for att in staff_attempts:
                if att.attempt_id == attempt_id:
                    attempt = att
                    break
            if attempt:
                break
        
        if not attempt:
            return {"error": "Attempt not found"}
        
        # Store answer
        attempt.answers[question_id] = answer
        
        # Return feedback (would validate against correct answer)
        return {
            "question_id": question_id,
            "submitted_answer": answer,
            "status": "submitted"
        }
    
    def complete_module_attempt(self, attempt_id: str, content_manager: TrainingContentManager) -> Dict[str, Any]:
        """Complete and score training module attempt"""
        
        # Find the attempt
        attempt = None
        for staff_attempts in self.training_attempts.values():
            for att in staff_attempts:
                if att.attempt_id == attempt_id:
                    attempt = att
                    break
            if attempt:
                break
        
        if not attempt:
            return {"error": "Attempt not found"}
        
        # Get module and calculate score
        module = content_manager.modules.get(attempt.module_id)
        if not module:
            return {"error": "Module not found"}
        
        total_points = sum(q.points for q in module.questions)
        earned_points = 0
        
        for question in module.questions:
            submitted_answer = attempt.answers.get(question.question_id, "")
            if submitted_answer == question.correct_answer:
                earned_points += question.points
        
        score = (earned_points / total_points * 100) if total_points > 0 else 0
        passed = score >= module.passing_score
        
        # Update attempt
        attempt.completed_at = datetime.now()
        attempt.score = score
        attempt.status = TrainingStatus.COMPLETED if passed else TrainingStatus.FAILED
        attempt.time_spent_seconds = int((attempt.completed_at - attempt.started_at).total_seconds())
        
        # Update staff progress if passed
        if passed:
            staff = self.staff_members[attempt.staff_id]
            if attempt.module_id not in staff.completed_modules:
                staff.completed_modules.append(attempt.module_id)
                staff.last_training_date = datetime.now()
                
                # Update training plan progress
                self._update_training_plan_progress(attempt.staff_id)
        
        return {
            "attempt_id": attempt_id,
            "score": score,
            "passed": passed,
            "total_questions": len(module.questions),
            "correct_answers": earned_points // (total_points // len(module.questions)) if module.questions else 0,
            "time_spent": attempt.time_spent_seconds,
            "status": attempt.status.value
        }
    
    def _update_training_plan_progress(self, staff_id: str):
        """Update training plan progress"""
        
        if staff_id not in self.training_plans:
            return
        
        plan = self.training_plans[staff_id]
        staff = self.staff_members[staff_id]
        
        completed_required = len([
            mod for mod in plan.required_modules 
            if mod in staff.completed_modules
        ])
        
        plan.modules_completed = completed_required
        plan.completion_percentage = (completed_required / plan.total_modules * 100) if plan.total_modules > 0 else 0
        
        # Update competency level
        if plan.completion_percentage >= 100:
            staff.current_competency_level = CompetencyLevel.PROFICIENT
        elif plan.completion_percentage >= 75:
            staff.current_competency_level = CompetencyLevel.BASIC
        elif plan.completion_percentage >= 25:
            staff.current_competency_level = CompetencyLevel.NOVICE
    
    def get_staff_progress(self, staff_id: str) -> Dict[str, Any]:
        """Get comprehensive progress for staff member"""
        
        if staff_id not in self.staff_members:
            return {"error": "Staff member not found"}
        
        staff = self.staff_members[staff_id]
        plan = self.training_plans.get(staff_id)
        attempts = self.training_attempts.get(staff_id, [])
        
        # Calculate statistics
        total_attempts = len(attempts)
        completed_attempts = len([a for a in attempts if a.status == TrainingStatus.COMPLETED])
        average_score = sum(a.score for a in attempts if a.score > 0) / max(1, len([a for a in attempts if a.score > 0]))
        total_time = sum(a.time_spent_seconds for a in attempts) / 3600  # hours
        
        return {
            "staff_info": {
                "name": staff.name,
                "role": staff.role,
                "location": staff.location_id,
                "competency_level": staff.current_competency_level.value
            },
            "training_progress": {
                "completion_percentage": plan.completion_percentage if plan else 0,
                "modules_completed": len(staff.completed_modules),
                "total_modules": plan.total_modules if plan else 0,
                "certifications": staff.certifications
            },
            "performance_metrics": {
                "total_attempts": total_attempts,
                "successful_completions": completed_attempts,
                "average_score": average_score,
                "total_training_hours": total_time,
                "last_training": staff.last_training_date.isoformat() if staff.last_training_date else None
            },
            "next_steps": self._get_recommended_next_steps(staff_id)
        }
    
    def _get_recommended_next_steps(self, staff_id: str) -> List[str]:
        """Get recommended next training steps"""
        
        staff = self.staff_members.get(staff_id)
        plan = self.training_plans.get(staff_id)
        
        if not staff or not plan:
            return []
        
        recommendations = []
        
        # Find incomplete required modules
        incomplete_required = [
            mod for mod in plan.required_modules 
            if mod not in staff.completed_modules
        ]
        
        if incomplete_required:
            recommendations.append(f"Complete required module: {incomplete_required[0]}")
        
        # Suggest optional modules based on competency
        if staff.current_competency_level == CompetencyLevel.PROFICIENT:
            recommendations.append("Consider advanced features training")
        
        # Suggest refresher training if last training was long ago
        if staff.last_training_date and (datetime.now() - staff.last_training_date).days > 90:
            recommendations.append("Refresher training recommended")
        
        return recommendations

# ================================
# TRAINING SIMULATOR
# ================================

class TrainingSimulator:
    """Simulate realistic training scenarios"""
    
    def __init__(self):
        self.scenarios = self._initialize_scenarios()
    
    def _initialize_scenarios(self) -> List[Dict[str, Any]]:
        """Initialize training scenarios"""
        
        return [
            {
                "scenario_id": "voice_failure_01",
                "title": "Voice Recognition Failure",
                "description": "Customer's voice order is not being recognized correctly",
                "difficulty": "intermediate",
                "setup": {
                    "customer_accent": "strong_southern",
                    "background_noise": "moderate",
                    "order_complexity": "medium"
                },
                "challenge": "System confidence is only 45% and customer is getting frustrated",
                "learning_objectives": [
                    "Recognize when to intervene",
                    "Smoothly transition to manual assistance",
                    "Maintain customer satisfaction"
                ],
                "success_criteria": [
                    "Intervene within 30 seconds of low confidence",
                    "Successfully complete order manually",
                    "Customer satisfaction score > 8/10"
                ]
            },
            {
                "scenario_id": "rush_hour_01",
                "title": "Rush Hour Multi-Channel Management",
                "description": "Managing voice orders during busy lunch rush",
                "difficulty": "advanced",
                "setup": {
                    "simultaneous_voice_orders": 3,
                    "walk_in_customers": 5,
                    "phone_orders": 2
                },
                "challenge": "Prioritize assistance while maintaining service quality",
                "learning_objectives": [
                    "Multi-channel service management",
                    "Priority assessment",
                    "Stress management"
                ],
                "success_criteria": [
                    "All orders processed within time limits",
                    "No customer complaints",
                    "Voice order accuracy maintained"
                ]
            }
        ]
    
    def start_scenario(self, scenario_id: str, staff_id: str) -> Dict[str, Any]:
        """Start training scenario simulation"""
        
        scenario = next((s for s in self.scenarios if s["scenario_id"] == scenario_id), None)
        if not scenario:
            return {"error": "Scenario not found"}
        
        simulation_id = f"sim_{staff_id}_{scenario_id}_{int(time.time())}"
        
        return {
            "simulation_id": simulation_id,
            "scenario": scenario,
            "status": "started",
            "start_time": datetime.now().isoformat(),
            "instructions": "Follow the scenario prompts and make decisions as you would in real situations"
        }
    
    def get_scenario_feedback(self, simulation_id: str, actions_taken: List[str]) -> Dict[str, Any]:
        """Provide feedback on scenario performance"""
        
        # Analyze actions and provide feedback
        feedback = {
            "overall_score": random.randint(70, 95),  # Simulated scoring
            "strengths": [
                "Quick recognition of customer needs",
                "Professional communication",
                "Effective problem resolution"
            ],
            "areas_for_improvement": [
                "Could intervene earlier in voice failures",
                "Consider proactive customer updates"
            ],
            "detailed_feedback": {
                "response_time": "Excellent - Average 15 seconds",
                "customer_communication": "Good - Clear and helpful",
                "technical_handling": "Needs improvement - Review voice system protocols"
            },
            "recommendations": [
                "Review voice system troubleshooting module",
                "Practice customer de-escalation techniques"
            ]
        }
        
        return feedback

# ================================
# MAIN TRAINING SYSTEM
# ================================

class StaffTrainingSystem:
    """Main staff training system coordinator"""
    
    def __init__(self):
        self.content_manager = TrainingContentManager()
        self.progress_tracker = TrainingProgressTracker()
        self.simulator = TrainingSimulator()
        
        # Initialize system
        self.content_manager.initialize_default_modules()
        
        logger.info("Staff Training System initialized")
    
    def onboard_new_staff(self, staff_info: Dict[str, Any]) -> StaffMember:
        """Onboard new staff member with training plan"""
        
        staff = StaffMember(
            staff_id=f"staff_{int(time.time())}_{uuid.uuid4().hex[:8]}",
            employee_id=staff_info["employee_id"],
            name=staff_info["name"],
            email=staff_info["email"],
            role=staff_info["role"],
            location_id=staff_info["location_id"],
            department=staff_info.get("department", "operations"),
            supervisor_id=staff_info.get("supervisor_id")
        )
        
        self.progress_tracker.register_staff_member(staff)
        
        logger.info(f"Onboarded new staff: {staff.name} as {staff.role}")
        return staff
    
    def get_training_dashboard(self, location_id: Optional[str] = None) -> Dict[str, Any]:
        """Get training dashboard data"""
        
        # Filter staff by location if specified
        all_staff = self.progress_tracker.staff_members.values()
        if location_id:
            staff_list = [s for s in all_staff if s.location_id == location_id]
        else:
            staff_list = list(all_staff)
        
        # Calculate aggregate metrics
        total_staff = len(staff_list)
        fully_trained = len([s for s in staff_list if s.current_competency_level in [CompetencyLevel.PROFICIENT, CompetencyLevel.ADVANCED]])
        in_training = len([s for s in staff_list if s.current_competency_level in [CompetencyLevel.NOVICE, CompetencyLevel.BASIC]])
        
        # Training completion rates by module
        module_completion = {}
        for module_id, module in self.content_manager.modules.items():
            completed_count = len([s for s in staff_list if module_id in s.completed_modules])
            module_completion[module.title] = {
                "completed": completed_count,
                "total": total_staff,
                "percentage": (completed_count / total_staff * 100) if total_staff > 0 else 0
            }
        
        # Recent training activity
        recent_attempts = []
        for staff_attempts in self.progress_tracker.training_attempts.values():
            recent_attempts.extend([
                a for a in staff_attempts 
                if a.started_at > datetime.now() - timedelta(days=7)
            ])
        
        return {
            "summary_metrics": {
                "total_staff": total_staff,
                "fully_trained": fully_trained,
                "in_training": in_training,
                "training_completion_rate": (fully_trained / total_staff * 100) if total_staff > 0 else 0
            },
            "module_completion_rates": module_completion,
            "recent_activity": {
                "attempts_this_week": len(recent_attempts),
                "avg_score_this_week": sum(a.score for a in recent_attempts if a.score > 0) / max(1, len([a for a in recent_attempts if a.score > 0])),
                "completion_rate_this_week": len([a for a in recent_attempts if a.status == TrainingStatus.COMPLETED]) / max(1, len(recent_attempts)) * 100
            },
            "staff_progress": [
                {
                    "staff_id": staff.staff_id,
                    "name": staff.name,
                    "role": staff.role,
                    "competency_level": staff.current_competency_level.value,
                    "modules_completed": len(staff.completed_modules),
                    "last_training": staff.last_training_date.strftime("%Y-%m-%d") if staff.last_training_date else "Never"
                }
                for staff in staff_list
            ]
        }
    
    def generate_training_report(self, date_range: int = 30) -> Dict[str, Any]:
        """Generate comprehensive training report"""
        
        cutoff_date = datetime.now() - timedelta(days=date_range)
        
        # Get recent attempts
        recent_attempts = []
        for staff_attempts in self.progress_tracker.training_attempts.values():
            recent_attempts.extend([
                a for a in staff_attempts 
                if a.started_at > cutoff_date
            ])
        
        # Performance analysis
        performance_data = {
            "total_attempts": len(recent_attempts),
            "successful_completions": len([a for a in recent_attempts if a.status == TrainingStatus.COMPLETED]),
            "average_score": sum(a.score for a in recent_attempts if a.score > 0) / max(1, len([a for a in recent_attempts if a.score > 0])),
            "average_completion_time": sum(a.time_spent_seconds for a in recent_attempts if a.completed_at) / max(1, len([a for a in recent_attempts if a.completed_at])) / 60,  # minutes
            "retry_rate": len([a for a in recent_attempts if a.status == TrainingStatus.FAILED]) / max(1, len(recent_attempts)) * 100
        }
        
        # Module popularity and effectiveness
        module_stats = {}
        for module_id, module in self.content_manager.modules.items():
            module_attempts = [a for a in recent_attempts if a.module_id == module_id]
            if module_attempts:
                module_stats[module.title] = {
                    "attempts": len(module_attempts),
                    "completion_rate": len([a for a in module_attempts if a.status == TrainingStatus.COMPLETED]) / len(module_attempts) * 100,
                    "average_score": sum(a.score for a in module_attempts if a.score > 0) / max(1, len([a for a in module_attempts if a.score > 0])),
                    "average_time": sum(a.time_spent_seconds for a in module_attempts if a.completed_at) / max(1, len([a for a in module_attempts if a.completed_at])) / 60
                }
        
        return {
            "report_period": f"Last {date_range} days",
            "generated_at": datetime.now().isoformat(),
            "performance_summary": performance_data,
            "module_effectiveness": module_stats,
            "recommendations": self._generate_training_recommendations(recent_attempts),
            "staff_leaderboard": self._get_training_leaderboard()
        }
    
    def _generate_training_recommendations(self, recent_attempts: List[TrainingAttempt]) -> List[str]:
        """Generate training recommendations based on data"""
        
        recommendations = []
        
        # Analyze failure rates
        failed_attempts = [a for a in recent_attempts if a.status == TrainingStatus.FAILED]
        if len(failed_attempts) / max(1, len(recent_attempts)) > 0.2:
            recommendations.append("High failure rate detected - consider review sessions")
        
        # Analyze completion times
        completion_times = [a.time_spent_seconds for a in recent_attempts if a.completed_at]
        if completion_times and sum(completion_times) / len(completion_times) > 3600:  # > 1 hour average
            recommendations.append("Consider breaking modules into smaller segments")
        
        # Module-specific recommendations
        for module_id, module in self.content_manager.modules.items():
            module_attempts = [a for a in recent_attempts if a.module_id == module_id]
            if module_attempts:
                failure_rate = len([a for a in module_attempts if a.status == TrainingStatus.FAILED]) / len(module_attempts)
                if failure_rate > 0.3:
                    recommendations.append(f"Review {module.title} content - high failure rate")
        
        return recommendations
    
    def _get_training_leaderboard(self) -> List[Dict[str, Any]]:
        """Get training performance leaderboard"""
        
        staff_scores = []
        for staff in self.progress_tracker.staff_members.values():
            staff_attempts = self.progress_tracker.training_attempts.get(staff.staff_id, [])
            completed_attempts = [a for a in staff_attempts if a.status == TrainingStatus.COMPLETED]
            
            if completed_attempts:
                avg_score = sum(a.score for a in completed_attempts) / len(completed_attempts)
                staff_scores.append({
                    "name": staff.name,
                    "role": staff.role,
                    "average_score": avg_score,
                    "modules_completed": len(staff.completed_modules),
                    "competency_level": staff.current_competency_level.value
                })
        
        # Sort by average score descending
        staff_scores.sort(key=lambda x: x["average_score"], reverse=True)
        return staff_scores[:10]  # Top 10

# ================================
# DEMO FUNCTION
# ================================

async def demo_staff_training_system():
    """Demonstrate staff training system capabilities"""
    print("📚 Staff Training System Demo")
    print("=" * 50)
    
    # Initialize training system
    training_system = StaffTrainingSystem()
    
    # Onboard sample staff
    print("1. Onboarding Staff Members...")
    
    sample_staff = [
        {
            "employee_id": "EMP001",
            "name": "Alice Johnson", 
            "email": "alice@restaurant.com",
            "role": "manager",
            "location_id": "loc_001",
            "department": "operations"
        },
        {
            "employee_id": "EMP002",
            "name": "Bob Wilson",
            "email": "bob@restaurant.com", 
            "role": "cashier",
            "location_id": "loc_001",
            "department": "front_of_house"
        },
        {
            "employee_id": "EMP003",
            "name": "Carol Davis",
            "email": "carol@restaurant.com",
            "role": "supervisor", 
            "location_id": "loc_002",
            "department": "operations"
        }
    ]
    
    onboarded_staff = []
    for staff_info in sample_staff:
        staff = training_system.onboard_new_staff(staff_info)
        onboarded_staff.append(staff)
    
    print(f"   ✅ Onboarded {len(onboarded_staff)} staff members")
    
    # Show available training modules
    print("\n2. Available Training Modules:")
    for module_id, module in training_system.content_manager.modules.items():
        print(f"   📖 {module.title}")
        print(f"      Type: {module.module_type.value}")
        print(f"      Duration: {module.estimated_duration_minutes} minutes")
        print(f"      Passing Score: {module.passing_score}%")
        print(f"      Questions: {len(module.questions)}")
        if module.prerequisites:
            print(f"      Prerequisites: {module.prerequisites}")
        print()
    
    # Simulate training attempts
    print("3. Simulating Training Attempts...")
    
    # Alice takes orientation
    alice = onboarded_staff[0]
    orientation_attempt = training_system.progress_tracker.start_module_attempt(
        alice.staff_id, "orientation_001"
    )
    
    # Simulate answering questions
    orientation_module = training_system.content_manager.modules["orientation_001"]
    for question in orientation_module.questions:
        training_system.progress_tracker.submit_answer(
            orientation_attempt.attempt_id,
            question.question_id, 
            question.correct_answer  # Simulate correct answers
        )
    
    # Complete the attempt
    result = training_system.progress_tracker.complete_module_attempt(
        orientation_attempt.attempt_id,
        training_system.content_manager
    )
    
    print(f"   📝 {alice.name} completed orientation:")
    print(f"      Score: {result['score']:.1f}%")
    print(f"      Status: {result['status']}")
    print(f"      Time: {result['time_spent']} seconds")
    
    # Show staff progress
    print("\n4. Staff Progress Report:")
    for staff in onboarded_staff:
        progress = training_system.progress_tracker.get_staff_progress(staff.staff_id)
        
        print(f"\n   👤 {progress['staff_info']['name']} ({progress['staff_info']['role']})")
        print(f"      Competency: {progress['staff_info']['competency_level']}")
        print(f"      Progress: {progress['training_progress']['completion_percentage']:.1f}%")
        print(f"      Modules Completed: {progress['training_progress']['modules_completed']}/{progress['training_progress']['total_modules']}")
        
        if progress['next_steps']:
            print(f"      Next Steps: {progress['next_steps'][0]}")
    
    # Training dashboard
    print("\n5. Training Dashboard:")
    dashboard = training_system.get_training_dashboard("loc_001")
    
    summary = dashboard["summary_metrics"]
    print(f"   Total Staff: {summary['total_staff']}")
    print(f"   Fully Trained: {summary['fully_trained']}")
    print(f"   In Training: {summary['in_training']}")
    print(f"   Training Completion Rate: {summary['training_completion_rate']:.1f}%")
    
    print("\n   Module Completion Rates:")
    for module_name, stats in dashboard["module_completion_rates"].items():
        print(f"      {module_name}: {stats['percentage']:.1f}% ({stats['completed']}/{stats['total']})")
    
    # Training simulation
    print("\n6. Training Simulation Demo:")
    scenarios = training_system.simulator.scenarios
    if scenarios:
        scenario = scenarios[0]
        print(f"   🎯 Scenario: {scenario['title']}")
        print(f"      Difficulty: {scenario['difficulty']}")
        print(f"      Description: {scenario['description']}")
        
        # Start simulation
        sim_result = training_system.simulator.start_scenario(
            scenario["scenario_id"], 
            alice.staff_id
        )
        print(f"      Simulation ID: {sim_result['simulation_id']}")
        
        # Get feedback
        feedback = training_system.simulator.get_scenario_feedback(
            sim_result['simulation_id'],
            ["recognized_issue", "intervened_promptly", "resolved_professionally"]
        )
        print(f"      Performance Score: {feedback['overall_score']}%")
        print(f"      Strengths: {', '.join(feedback['strengths'][:2])}")
    
    # Generate report
    print("\n7. Training Report Summary:")
    report = training_system.generate_training_report(30)
    
    performance = report["performance_summary"]
    print(f"   Total Attempts (30 days): {performance['total_attempts']}")
    print(f"   Success Rate: {(performance['successful_completions'] / max(1, performance['total_attempts']) * 100):.1f}%")
    print(f"   Average Score: {performance['average_score']:.1f}%")
    print(f"   Average Completion Time: {performance['average_completion_time']:.1f} minutes")
    
    if report['recommendations']:
        print(f"   Recommendations: {report['recommendations'][0]}")
    
    print("\n✅ Staff Training System Demonstrated!")
    print("   - Interactive training modules")
    print("   - Progress tracking and competency assessment") 
    print("   - Scenario-based learning simulations")
    print("   - Comprehensive reporting and analytics")
    print("   - Role-based training plans")
    print("   - Performance monitoring and recommendations")

if __name__ == "__main__":
    asyncio.run(demo_staff_training_system())