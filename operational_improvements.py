"""
Operational Improvements System for GhostVoice
Enhanced error recovery, smart retry logic, and performance optimization
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import threading
import statistics
from concurrent.futures import ThreadPoolExecutor
import weakref
import gc

logger = logging.getLogger(__name__)

# ================================
# OPERATIONAL DATA MODELS
# ================================

class ErrorSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TimeoutReason(Enum):
    USER_INACTIVITY = "user_inactivity"
    SYSTEM_OVERLOAD = "system_overload"
    VOICE_PROVIDER_TIMEOUT = "voice_provider_timeout"
    NETWORK_TIMEOUT = "network_timeout"
    PROCESSING_TIMEOUT = "processing_timeout"

class DegradationLevel(Enum):
    NORMAL = "normal"
    REDUCED_FEATURES = "reduced_features"
    ESSENTIAL_ONLY = "essential_only"
    EMERGENCY_MODE = "emergency_mode"

@dataclass
class OperationalError:
    """Comprehensive error tracking"""
    error_id: str
    timestamp: datetime
    component: str
    error_type: str
    severity: ErrorSeverity
    message: str
    context: Dict[str, Any] = field(default_factory=dict)
    session_id: Optional[str] = None
    customer_impact: bool = False
    resolution_attempts: List[str] = field(default_factory=list)
    resolved: bool = False
    resolution_time: Optional[datetime] = None

@dataclass
class RetryConfiguration:
    """Smart retry logic configuration"""
    max_attempts: int = 3
    base_delay: float = 1.0  # seconds
    max_delay: float = 60.0  # seconds
    exponential_backoff: bool = True
    jitter: bool = True
    retry_on_exceptions: List[type] = field(default_factory=list)
    success_callback: Optional[Callable] = None
    failure_callback: Optional[Callable] = None

@dataclass
class TimeoutConfig:
    """Timeout configuration for different operations"""
    user_interaction_timeout: int = 300  # 5 minutes
    voice_response_timeout: int = 10     # 10 seconds
    api_call_timeout: int = 30           # 30 seconds
    order_completion_timeout: int = 1800 # 30 minutes
    cleanup_grace_period: int = 60       # 1 minute

@dataclass
class PerformanceMetrics:
    """Real-time performance tracking"""
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    active_sessions: int = 0
    avg_response_time: float = 0.0
    error_rate: float = 0.0
    throughput: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)

# ================================
# SMART RETRY SYSTEM
# ================================

class SmartRetryManager:
    """Intelligent retry system with adaptive backoff"""
    
    def __init__(self):
        self.retry_history: Dict[str, List[datetime]] = {}
        self.success_rates: Dict[str, float] = {}
        self.adaptive_configs: Dict[str, RetryConfiguration] = {}
        
    async def execute_with_retry(self, 
                               operation: Callable,
                               operation_id: str,
                               config: Optional[RetryConfiguration] = None,
                               *args, **kwargs) -> Any:
        """Execute operation with intelligent retry logic"""
        
        if config is None:
            config = self._get_adaptive_config(operation_id)
        
        last_exception = None
        
        for attempt in range(config.max_attempts):
            try:
                # Record attempt
                self._record_attempt(operation_id)
                
                # Execute operation
                start_time = time.time()
                result = await self._safe_execute(operation, *args, **kwargs)
                execution_time = time.time() - start_time
                
                # Record success
                self._record_success(operation_id, execution_time)
                
                # Success callback
                if config.success_callback:
                    try:
                        await config.success_callback(result, attempt + 1)
                    except Exception as e:
                        logger.warning(f"Success callback failed: {e}")
                
                return result
                
            except Exception as e:
                last_exception = e
                self._record_failure(operation_id, e)
                
                # Check if we should retry this exception
                if not self._should_retry(e, config):
                    break
                
                # Calculate delay for next attempt
                if attempt < config.max_attempts - 1:
                    delay = self._calculate_delay(attempt, config)
                    logger.info(f"Retrying {operation_id} in {delay:.2f}s (attempt {attempt + 1}/{config.max_attempts})")
                    await asyncio.sleep(delay)
        
        # All attempts failed
        if config.failure_callback:
            try:
                await config.failure_callback(last_exception, config.max_attempts)
            except Exception as e:
                logger.warning(f"Failure callback failed: {e}")
        
        raise last_exception
    
    async def _safe_execute(self, operation: Callable, *args, **kwargs) -> Any:
        """Safely execute operation (sync or async)"""
        if asyncio.iscoroutinefunction(operation):
            return await operation(*args, **kwargs)
        else:
            return operation(*args, **kwargs)
    
    def _get_adaptive_config(self, operation_id: str) -> RetryConfiguration:
        """Get adaptive retry configuration based on historical performance"""
        if operation_id not in self.adaptive_configs:
            # Create default config
            self.adaptive_configs[operation_id] = RetryConfiguration()
        
        config = self.adaptive_configs[operation_id]
        success_rate = self.success_rates.get(operation_id, 1.0)
        
        # Adapt config based on success rate
        if success_rate < 0.5:
            # Low success rate - increase retries and delay
            config.max_attempts = min(5, config.max_attempts + 1)
            config.base_delay = min(5.0, config.base_delay * 1.5)
        elif success_rate > 0.9:
            # High success rate - reduce retries
            config.max_attempts = max(1, config.max_attempts - 1)
            config.base_delay = max(0.5, config.base_delay * 0.8)
        
        return config
    
    def _should_retry(self, exception: Exception, config: RetryConfiguration) -> bool:
        """Determine if exception should trigger retry"""
        if not config.retry_on_exceptions:
            # Default retry conditions
            retry_exceptions = (
                ConnectionError, TimeoutError, 
                OSError, asyncio.TimeoutError
            )
            return isinstance(exception, retry_exceptions)
        
        return any(isinstance(exception, exc_type) for exc_type in config.retry_on_exceptions)
    
    def _calculate_delay(self, attempt: int, config: RetryConfiguration) -> float:
        """Calculate delay with exponential backoff and jitter"""
        if config.exponential_backoff:
            delay = config.base_delay * (2 ** attempt)
        else:
            delay = config.base_delay
        
        # Apply maximum delay limit
        delay = min(delay, config.max_delay)
        
        # Add jitter to prevent thundering herd
        if config.jitter:
            import random
            jitter_factor = random.uniform(0.5, 1.5)
            delay *= jitter_factor
        
        return delay
    
    def _record_attempt(self, operation_id: str):
        """Record retry attempt"""
        if operation_id not in self.retry_history:
            self.retry_history[operation_id] = []
        self.retry_history[operation_id].append(datetime.now())
    
    def _record_success(self, operation_id: str, execution_time: float):
        """Record successful operation"""
        # Update success rate
        recent_attempts = self._get_recent_attempts(operation_id)
        if recent_attempts:
            success_count = len([a for a in recent_attempts if a.get('success', False)])
            self.success_rates[operation_id] = success_count / len(recent_attempts)
        
        logger.debug(f"Operation {operation_id} succeeded in {execution_time:.3f}s")
    
    def _record_failure(self, operation_id: str, exception: Exception):
        """Record failed operation"""
        logger.warning(f"Operation {operation_id} failed: {exception}")
    
    def _get_recent_attempts(self, operation_id: str, hours: int = 24) -> List[Dict]:
        """Get recent attempts for success rate calculation"""
        # Simplified implementation - would track detailed attempt history
        return []

# ================================
# TIMEOUT MANAGEMENT SYSTEM
# ================================

class TimeoutManager:
    """Intelligent timeout handling for all operations"""
    
    def __init__(self, config: TimeoutConfig = None):
        self.config = config or TimeoutConfig()
        self.active_timeouts: Dict[str, asyncio.Task] = {}
        self.timeout_callbacks: Dict[str, Callable] = {}
        
    async def execute_with_timeout(self,
                                 operation: Callable,
                                 timeout_seconds: float,
                                 timeout_id: str,
                                 timeout_callback: Optional[Callable] = None,
                                 *args, **kwargs) -> Any:
        """Execute operation with timeout handling"""
        
        timeout_task = None
        operation_task = None
        
        try:
            # Create timeout task
            timeout_task = asyncio.create_task(asyncio.sleep(timeout_seconds))
            
            # Create operation task
            if asyncio.iscoroutinefunction(operation):
                operation_task = asyncio.create_task(operation(*args, **kwargs))
            else:
                operation_task = asyncio.create_task(asyncio.to_thread(operation, *args, **kwargs))
            
            # Store timeout reference
            self.active_timeouts[timeout_id] = timeout_task
            
            # Wait for first to complete
            done, pending = await asyncio.wait(
                [timeout_task, operation_task],
                return_when=asyncio.FIRST_COMPLETED
            )
            
            # Cancel pending tasks
            for task in pending:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            
            # Check results
            if timeout_task in done:
                # Timeout occurred
                await self._handle_timeout(timeout_id, timeout_callback)
                raise asyncio.TimeoutError(f"Operation {timeout_id} timed out after {timeout_seconds}s")
            else:
                # Operation completed
                return operation_task.result()
                
        finally:
            # Cleanup
            if timeout_id in self.active_timeouts:
                del self.active_timeouts[timeout_id]
            
            # Cancel any remaining tasks
            for task in [timeout_task, operation_task]:
                if task and not task.done():
                    task.cancel()
    
    async def _handle_timeout(self, timeout_id: str, callback: Optional[Callable]):
        """Handle timeout event"""
        logger.warning(f"Timeout occurred for operation: {timeout_id}")
        
        if callback:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(timeout_id)
                else:
                    callback(timeout_id)
            except Exception as e:
                logger.error(f"Timeout callback failed: {e}")
    
    def cancel_timeout(self, timeout_id: str):
        """Cancel active timeout"""
        if timeout_id in self.active_timeouts:
            self.active_timeouts[timeout_id].cancel()
            del self.active_timeouts[timeout_id]
    
    async def cleanup_expired_sessions(self):
        """Clean up expired user sessions"""
        # This would integrate with session management
        logger.info("Cleaning up expired sessions")

# ================================
# ERROR RECOVERY SYSTEM
# ================================

class ErrorRecoveryManager:
    """Advanced error recovery and escalation"""
    
    def __init__(self):
        self.error_history: List[OperationalError] = []
        self.recovery_strategies: Dict[str, Callable] = {}
        self.escalation_rules: List[Dict[str, Any]] = []
        self.circuit_breakers: Dict[str, Dict[str, Any]] = {}
        
    def register_recovery_strategy(self, error_type: str, strategy: Callable):
        """Register recovery strategy for specific error types"""
        self.recovery_strategies[error_type] = strategy
        logger.info(f"Registered recovery strategy for {error_type}")
    
    async def handle_error(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Handle error with recovery strategies"""
        
        # Create error record
        operational_error = OperationalError(
            error_id=f"error_{int(time.time())}_{hash(str(error)) % 10000}",
            timestamp=datetime.now(),
            component=context.get('component', 'unknown'),
            error_type=type(error).__name__,
            severity=self._determine_severity(error, context),
            message=str(error),
            context=context,
            session_id=context.get('session_id'),
            customer_impact=context.get('customer_impact', False)
        )
        
        self.error_history.append(operational_error)
        
        # Try recovery strategies
        recovery_attempted = await self._attempt_recovery(operational_error)
        
        # Check for escalation
        await self._check_escalation(operational_error)
        
        # Update circuit breakers
        self._update_circuit_breakers(operational_error)
        
        return recovery_attempted
    
    async def _attempt_recovery(self, error: OperationalError) -> bool:
        """Attempt automated error recovery"""
        
        # Try specific recovery strategy
        if error.error_type in self.recovery_strategies:
            try:
                strategy = self.recovery_strategies[error.error_type]
                recovery_result = await self._execute_recovery_strategy(strategy, error)
                
                if recovery_result:
                    error.resolved = True
                    error.resolution_time = datetime.now()
                    error.resolution_attempts.append(f"auto_recovery_{error.error_type}")
                    logger.info(f"Successfully recovered from error {error.error_id}")
                    return True
                    
            except Exception as e:
                logger.error(f"Recovery strategy failed for {error.error_id}: {e}")
                error.resolution_attempts.append(f"recovery_failed_{e}")
        
        # Try generic recovery strategies
        generic_recoveries = [
            self._restart_component_recovery,
            self._fallback_mode_recovery,
            self._graceful_degradation_recovery
        ]
        
        for recovery_func in generic_recoveries:
            try:
                if await recovery_func(error):
                    error.resolved = True
                    error.resolution_time = datetime.now()
                    error.resolution_attempts.append(recovery_func.__name__)
                    logger.info(f"Generic recovery succeeded for error {error.error_id}")
                    return True
            except Exception as e:
                logger.warning(f"Generic recovery {recovery_func.__name__} failed: {e}")
                error.resolution_attempts.append(f"{recovery_func.__name__}_failed")
        
        return False
    
    async def _execute_recovery_strategy(self, strategy: Callable, error: OperationalError) -> bool:
        """Execute recovery strategy safely"""
        if asyncio.iscoroutinefunction(strategy):
            return await strategy(error)
        else:
            return strategy(error)
    
    async def _restart_component_recovery(self, error: OperationalError) -> bool:
        """Attempt component restart recovery"""
        component = error.component
        
        # Simulate component restart
        logger.info(f"Attempting to restart component: {component}")
        await asyncio.sleep(1)  # Simulate restart time
        
        # Check if restart helps specific error types
        restartable_errors = [
            'ConnectionError', 'TimeoutError', 'BrokenPipeError'
        ]
        
        return error.error_type in restartable_errors
    
    async def _fallback_mode_recovery(self, error: OperationalError) -> bool:
        """Attempt fallback mode recovery"""
        if error.severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
            logger.info(f"Enabling fallback mode for error {error.error_id}")
            # Would enable fallback systems
            return True
        return False
    
    async def _graceful_degradation_recovery(self, error: OperationalError) -> bool:
        """Attempt graceful degradation"""
        if error.customer_impact:
            logger.info(f"Enabling graceful degradation for error {error.error_id}")
            # Would reduce system features gracefully
            return True
        return False
    
    def _determine_severity(self, error: Exception, context: Dict[str, Any]) -> ErrorSeverity:
        """Determine error severity based on type and context"""
        
        # Critical errors
        critical_errors = [
            'DatabaseError', 'SecurityError', 'AuthenticationError'
        ]
        if type(error).__name__ in critical_errors:
            return ErrorSeverity.CRITICAL
        
        # High severity errors
        high_errors = [
            'PaymentError', 'OrderProcessingError', 'VoiceProviderError'
        ]
        if type(error).__name__ in high_errors:
            return ErrorSeverity.HIGH
        
        # Customer-facing errors
        if context.get('customer_impact', False):
            return ErrorSeverity.MEDIUM
        
        # Default severity
        return ErrorSeverity.LOW
    
    async def _check_escalation(self, error: OperationalError):
        """Check if error should be escalated"""
        
        # Count recent errors of same type
        recent_errors = [
            e for e in self.error_history
            if e.error_type == error.error_type
            and e.timestamp > datetime.now() - timedelta(minutes=15)
        ]
        
        # Escalate if too many similar errors
        if len(recent_errors) >= 5:
            await self._escalate_error(error, f"Too many {error.error_type} errors")
        
        # Escalate critical errors immediately
        if error.severity == ErrorSeverity.CRITICAL:
            await self._escalate_error(error, "Critical error occurred")
    
    async def _escalate_error(self, error: OperationalError, reason: str):
        """Escalate error to human operators"""
        logger.critical(f"ESCALATING ERROR {error.error_id}: {reason}")
        
        # Would send notifications to operations team
        # Integration with alerting systems (PagerDuty, Slack, etc.)
    
    def _update_circuit_breakers(self, error: OperationalError):
        """Update circuit breaker states based on errors"""
        component = error.component
        
        if component not in self.circuit_breakers:
            self.circuit_breakers[component] = {
                'state': 'closed',  # closed, open, half_open
                'failure_count': 0,
                'last_failure': None,
                'success_count': 0
            }
        
        breaker = self.circuit_breakers[component]
        breaker['failure_count'] += 1
        breaker['last_failure'] = datetime.now()
        
        # Open circuit if too many failures
        if breaker['failure_count'] >= 5 and breaker['state'] == 'closed':
            breaker['state'] = 'open'
            logger.warning(f"Circuit breaker OPENED for component {component}")

# ================================
# PERFORMANCE OPTIMIZATION
# ================================

class PerformanceOptimizer:
    """System performance monitoring and optimization"""
    
    def __init__(self):
        self.metrics_history: List[PerformanceMetrics] = []
        self.optimization_rules: List[Dict[str, Any]] = []
        self.cache_manager = CacheManager()
        self.resource_monitor = ResourceMonitor()
        
    async def start_monitoring(self):
        """Start continuous performance monitoring"""
        while True:
            try:
                metrics = await self._collect_metrics()
                self.metrics_history.append(metrics)
                
                # Analyze and optimize
                await self._analyze_performance(metrics)
                await self._apply_optimizations(metrics)
                
                # Cleanup old metrics
                self._cleanup_old_metrics()
                
                await asyncio.sleep(30)  # Monitor every 30 seconds
                
            except Exception as e:
                logger.error(f"Performance monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _collect_metrics(self) -> PerformanceMetrics:
        """Collect current performance metrics"""
        return PerformanceMetrics(
            cpu_usage=await self.resource_monitor.get_cpu_usage(),
            memory_usage=await self.resource_monitor.get_memory_usage(),
            active_sessions=await self.resource_monitor.get_active_sessions(),
            avg_response_time=await self.resource_monitor.get_avg_response_time(),
            error_rate=await self.resource_monitor.get_error_rate(),
            throughput=await self.resource_monitor.get_throughput()
        )
    
    async def _analyze_performance(self, metrics: PerformanceMetrics):
        """Analyze performance and identify issues"""
        
        # High CPU usage
        if metrics.cpu_usage > 80:
            logger.warning(f"High CPU usage detected: {metrics.cpu_usage}%")
            await self._optimize_cpu_usage()
        
        # High memory usage
        if metrics.memory_usage > 85:
            logger.warning(f"High memory usage detected: {metrics.memory_usage}%")
            await self._optimize_memory_usage()
        
        # High error rate
        if metrics.error_rate > 5:
            logger.warning(f"High error rate detected: {metrics.error_rate}%")
            await self._optimize_error_handling()
        
        # Slow response times
        if metrics.avg_response_time > 2000:  # 2 seconds
            logger.warning(f"Slow response times detected: {metrics.avg_response_time}ms")
            await self._optimize_response_times()
    
    async def _apply_optimizations(self, metrics: PerformanceMetrics):
        """Apply performance optimizations"""
        
        # Dynamic cache optimization
        await self.cache_manager.optimize_cache_size(metrics.memory_usage)
        
        # Connection pool optimization
        await self._optimize_connection_pools(metrics.active_sessions)
        
        # Garbage collection optimization
        if metrics.memory_usage > 70:
            await self._trigger_garbage_collection()
    
    async def _optimize_cpu_usage(self):
        """Optimize CPU usage"""
        logger.info("Applying CPU optimization strategies")
        
        # Reduce background task frequency
        # Optimize algorithmic complexity
        # Load balance requests
    
    async def _optimize_memory_usage(self):
        """Optimize memory usage"""
        logger.info("Applying memory optimization strategies")
        
        # Clear unnecessary caches
        await self.cache_manager.clear_old_entries()
        
        # Optimize object lifecycles
        # Reduce memory allocations
    
    async def _optimize_error_handling(self):
        """Optimize error handling"""
        logger.info("Optimizing error handling")
        
        # Improve error recovery
        # Optimize retry logic
        # Enhance logging efficiency
    
    async def _optimize_response_times(self):
        """Optimize response times"""
        logger.info("Optimizing response times")
        
        # Enable aggressive caching
        await self.cache_manager.enable_aggressive_caching()
        
        # Optimize database queries
        # Reduce network latency
    
    async def _optimize_connection_pools(self, active_sessions: int):
        """Optimize connection pool sizes"""
        optimal_pool_size = min(active_sessions * 2, 50)
        logger.debug(f"Optimizing connection pool to {optimal_pool_size}")
    
    async def _trigger_garbage_collection(self):
        """Trigger garbage collection"""
        logger.info("Triggering garbage collection")
        gc.collect()
    
    def _cleanup_old_metrics(self):
        """Clean up old performance metrics"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        self.metrics_history = [
            m for m in self.metrics_history
            if m.timestamp > cutoff_time
        ]

# ================================
# GRACEFUL DEGRADATION
# ================================

class GracefulDegradationManager:
    """Manage system degradation gracefully during issues"""
    
    def __init__(self):
        self.current_level = DegradationLevel.NORMAL
        self.degradation_history: List[Dict[str, Any]] = []
        self.essential_features = [
            'order_taking', 'payment_processing', 'order_status'
        ]
        self.non_essential_features = [
            'analytics', 'recommendations', 'social_sharing'
        ]
    
    async def assess_system_health(self) -> DegradationLevel:
        """Assess current system health and determine degradation level"""
        
        # Get current metrics
        error_rate = await self._get_current_error_rate()
        response_time = await self._get_current_response_time()
        resource_usage = await self._get_current_resource_usage()
        
        # Determine appropriate degradation level
        if error_rate > 20 or response_time > 10000:  # 10 seconds
            return DegradationLevel.EMERGENCY_MODE
        elif error_rate > 10 or response_time > 5000 or resource_usage > 90:
            return DegradationLevel.ESSENTIAL_ONLY
        elif error_rate > 5 or response_time > 2000 or resource_usage > 80:
            return DegradationLevel.REDUCED_FEATURES
        else:
            return DegradationLevel.NORMAL
    
    async def apply_degradation(self, level: DegradationLevel):
        """Apply system degradation to specified level"""
        
        if level == self.current_level:
            return  # No change needed
        
        logger.warning(f"Applying system degradation: {self.current_level.value} -> {level.value}")
        
        # Record degradation event
        self.degradation_history.append({
            'timestamp': datetime.now(),
            'from_level': self.current_level.value,
            'to_level': level.value,
            'reason': 'automated_health_check'
        })
        
        # Apply degradation based on level
        if level == DegradationLevel.REDUCED_FEATURES:
            await self._disable_non_essential_features()
        elif level == DegradationLevel.ESSENTIAL_ONLY:
            await self._enable_essential_only_mode()
        elif level == DegradationLevel.EMERGENCY_MODE:
            await self._enable_emergency_mode()
        elif level == DegradationLevel.NORMAL:
            await self._restore_normal_operation()
        
        self.current_level = level
    
    async def _disable_non_essential_features(self):
        """Disable non-essential features to improve performance"""
        logger.info("Disabling non-essential features")
        
        # Disable analytics collection
        # Reduce logging verbosity
        # Disable recommendation engine
        # Simplify UI elements
    
    async def _enable_essential_only_mode(self):
        """Enable only essential features"""
        logger.info("Enabling essential-only mode")
        
        # Keep only: order taking, payment, status updates
        # Disable: analytics, social features, recommendations
        # Simplify all interactions
        # Reduce API complexity
    
    async def _enable_emergency_mode(self):
        """Enable emergency mode with minimal functionality"""
        logger.critical("ENABLING EMERGENCY MODE")
        
        # Cache everything locally
        # Disable all non-critical features
        # Enable human escalation for all orders
        # Show system status messages to users
    
    async def _restore_normal_operation(self):
        """Restore normal system operation"""
        logger.info("Restoring normal operation")
        
        # Re-enable all features
        # Restore full functionality
        # Clear emergency flags
    
    async def _get_current_error_rate(self) -> float:
        """Get current system error rate"""
        # Would integrate with error tracking
        return 2.5  # Example: 2.5% error rate
    
    async def _get_current_response_time(self) -> float:
        """Get current average response time"""
        # Would integrate with performance monitoring
        return 750.0  # Example: 750ms average response time
    
    async def _get_current_resource_usage(self) -> float:
        """Get current resource usage percentage"""
        # Would integrate with system monitoring
        return 65.0  # Example: 65% resource usage

# ================================
# UTILITY CLASSES
# ================================

class CacheManager:
    """Intelligent cache management"""
    
    def __init__(self):
        self.cache: Dict[str, Any] = {}
        self.cache_stats: Dict[str, Dict] = {}
        self.aggressive_mode = False
    
    async def optimize_cache_size(self, memory_usage: float):
        """Optimize cache size based on memory usage"""
        if memory_usage > 80:
            # Clear 50% of cache
            items_to_remove = len(self.cache) // 2
            oldest_items = sorted(self.cache.items(), key=lambda x: x[1].get('timestamp', 0))
            for key, _ in oldest_items[:items_to_remove]:
                del self.cache[key]
            logger.info(f"Cleared {items_to_remove} cache entries due to high memory usage")
    
    async def clear_old_entries(self, max_age_hours: int = 24):
        """Clear old cache entries"""
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        old_keys = [
            key for key, value in self.cache.items()
            if value.get('timestamp', datetime.min) < cutoff_time
        ]
        for key in old_keys:
            del self.cache[key]
        logger.info(f"Cleared {len(old_keys)} old cache entries")
    
    async def enable_aggressive_caching(self):
        """Enable aggressive caching mode"""
        self.aggressive_mode = True
        logger.info("Enabled aggressive caching mode")

class ResourceMonitor:
    """System resource monitoring"""
    
    async def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage"""
        # Would use psutil or similar
        return 45.2  # Example value
    
    async def get_memory_usage(self) -> float:
        """Get current memory usage percentage"""
        # Would use psutil or similar
        return 67.8  # Example value
    
    async def get_active_sessions(self) -> int:
        """Get number of active sessions"""
        # Would integrate with session management
        return 23  # Example value
    
    async def get_avg_response_time(self) -> float:
        """Get average response time in milliseconds"""
        # Would integrate with performance tracking
        return 680.5  # Example value
    
    async def get_error_rate(self) -> float:
        """Get current error rate percentage"""
        # Would integrate with error tracking
        return 2.1  # Example value
    
    async def get_throughput(self) -> float:
        """Get current throughput (requests per second)"""
        # Would integrate with request tracking
        return 45.7  # Example value

# ================================
# MAIN OPERATIONAL MANAGER
# ================================

class OperationalManager:
    """Main operational improvements coordinator"""
    
    def __init__(self):
        self.retry_manager = SmartRetryManager()
        self.timeout_manager = TimeoutManager()
        self.error_recovery = ErrorRecoveryManager()
        self.performance_optimizer = PerformanceOptimizer()
        self.degradation_manager = GracefulDegradationManager()
        
        # Setup default recovery strategies
        self._setup_default_recovery_strategies()
        
        logger.info("Operational Manager initialized")
    
    def _setup_default_recovery_strategies(self):
        """Setup default error recovery strategies"""
        
        async def connection_error_recovery(error: OperationalError) -> bool:
            """Recovery strategy for connection errors"""
            logger.info(f"Attempting connection recovery for {error.error_id}")
            # Wait and retry connection
            await asyncio.sleep(2)
            return True  # Simulate successful recovery
        
        async def timeout_error_recovery(error: OperationalError) -> bool:
            """Recovery strategy for timeout errors"""
            logger.info(f"Attempting timeout recovery for {error.error_id}")
            # Increase timeout and retry
            return True
        
        self.error_recovery.register_recovery_strategy('ConnectionError', connection_error_recovery)
        self.error_recovery.register_recovery_strategy('TimeoutError', timeout_error_recovery)
    
    async def start_operational_monitoring(self):
        """Start all operational monitoring systems"""
        
        # Start performance monitoring
        perf_task = asyncio.create_task(self.performance_optimizer.start_monitoring())
        
        # Start degradation monitoring
        degradation_task = asyncio.create_task(self._monitor_degradation())
        
        # Start cleanup tasks
        cleanup_task = asyncio.create_task(self._periodic_cleanup())
        
        logger.info("Operational monitoring started")
        
        # Wait for tasks (they run indefinitely)
        await asyncio.gather(perf_task, degradation_task, cleanup_task)
    
    async def _monitor_degradation(self):
        """Monitor system health and apply degradation as needed"""
        while True:
            try:
                current_health = await self.degradation_manager.assess_system_health()
                await self.degradation_manager.apply_degradation(current_health)
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Degradation monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _periodic_cleanup(self):
        """Perform periodic system cleanup"""
        while True:
            try:
                logger.info("Performing periodic cleanup")
                
                # Cleanup expired timeouts
                await self.timeout_manager.cleanup_expired_sessions()
                
                # Cleanup old performance metrics
                await asyncio.sleep(1800)  # Every 30 minutes
                
            except Exception as e:
                logger.error(f"Cleanup error: {e}")
                await asyncio.sleep(1800)
    
    async def handle_operation_with_improvements(self,
                                               operation: Callable,
                                               operation_id: str,
                                               timeout_seconds: float = 30,
                                               retry_config: Optional[RetryConfiguration] = None,
                                               *args, **kwargs) -> Any:
        """Execute operation with all operational improvements applied"""
        
        # Wrap with timeout
        async def timeout_wrapped_operation(*args, **kwargs):
            return await self.timeout_manager.execute_with_timeout(
                operation, timeout_seconds, operation_id, None, *args, **kwargs
            )
        
        # Wrap with retry logic
        try:
            return await self.retry_manager.execute_with_retry(
                timeout_wrapped_operation, operation_id, retry_config, *args, **kwargs
            )
        except Exception as e:
            # Handle with error recovery
            context = {
                'component': 'operational_manager',
                'operation_id': operation_id,
                'customer_impact': True
            }
            
            recovered = await self.error_recovery.handle_error(e, context)
            
            if not recovered:
                # Re-raise if recovery failed
                raise
            
            # Retry once after recovery
            return await operation(*args, **kwargs)
    
    def get_operational_status(self) -> Dict[str, Any]:
        """Get comprehensive operational status"""
        return {
            'degradation_level': self.degradation_manager.current_level.value,
            'active_timeouts': len(self.timeout_manager.active_timeouts),
            'error_history_count': len(self.error_recovery.error_history),
            'circuit_breakers': self.error_recovery.circuit_breakers,
            'performance_metrics_count': len(self.performance_optimizer.metrics_history),
            'timestamp': datetime.now().isoformat()
        }

# ================================
# GLOBAL OPERATIONAL INSTANCE
# ================================

operational_manager = OperationalManager()

# ================================
# CONVENIENCE FUNCTIONS
# ================================

async def execute_with_improvements(operation: Callable, operation_id: str, *args, **kwargs) -> Any:
    """Execute operation with all operational improvements"""
    return await operational_manager.handle_operation_with_improvements(
        operation, operation_id, *args, **kwargs
    )

async def start_operational_systems():
    """Start all operational monitoring systems"""
    await operational_manager.start_operational_monitoring()

def get_operational_health() -> Dict[str, Any]:
    """Get current operational health status"""
    return operational_manager.get_operational_status()

# ================================
# DEMO AND TESTING
# ================================

async def demo_operational_improvements():
    """Demonstrate operational improvements"""
    print("🔧 Operational Improvements Demo")
    print("=" * 50)
    
    # Demo smart retry logic
    print("1. Smart Retry Logic Demo...")
    
    async def flaky_operation(attempt_count=[0]):
        attempt_count[0] += 1
        if attempt_count[0] < 3:
            raise ConnectionError(f"Connection failed on attempt {attempt_count[0]}")
        return f"Success on attempt {attempt_count[0]}"
    
    try:
        result = await operational_manager.retry_manager.execute_with_retry(
            flaky_operation, "demo_operation"
        )
        print(f"   ✅ Retry succeeded: {result}")
    except Exception as e:
        print(f"   ❌ Retry failed: {e}")
    
    # Demo timeout handling
    print("\n2. Timeout Handling Demo...")
    
    async def slow_operation():
        await asyncio.sleep(5)
        return "Slow operation completed"
    
    try:
        result = await operational_manager.timeout_manager.execute_with_timeout(
            slow_operation, 2.0, "demo_timeout"
        )
        print(f"   ✅ Operation completed: {result}")
    except asyncio.TimeoutError:
        print(f"   ⏰ Operation timed out as expected")
    
    # Demo error recovery
    print("\n3. Error Recovery Demo...")
    
    test_error = ConnectionError("Demo connection error")
    context = {
        'component': 'demo_component',
        'session_id': 'demo_session',
        'customer_impact': True
    }
    
    recovered = await operational_manager.error_recovery.handle_error(test_error, context)
    print(f"   {'✅ Recovery succeeded' if recovered else '❌ Recovery failed'}")
    
    # Demo graceful degradation
    print("\n4. Graceful Degradation Demo...")
    
    current_level = await operational_manager.degradation_manager.assess_system_health()
    print(f"   Current degradation level: {current_level.value}")
    
    # Simulate degradation
    await operational_manager.degradation_manager.apply_degradation(DegradationLevel.REDUCED_FEATURES)
    print(f"   Applied degradation: {operational_manager.degradation_manager.current_level.value}")
    
    # Demo performance metrics
    print("\n5. Performance Monitoring Demo...")
    
    metrics = await operational_manager.performance_optimizer._collect_metrics()
    print(f"   CPU Usage: {metrics.cpu_usage}%")
    print(f"   Memory Usage: {metrics.memory_usage}%")
    print(f"   Active Sessions: {metrics.active_sessions}")
    print(f"   Avg Response Time: {metrics.avg_response_time}ms")
    
    # Demo operational status
    print("\n6. Operational Status:")
    status = operational_manager.get_operational_status()
    print(f"   Degradation Level: {status['degradation_level']}")
    print(f"   Active Timeouts: {status['active_timeouts']}")
    print(f"   Error History: {status['error_history_count']} errors")
    
    print("\n✅ Operational Improvements Demonstrated!")
    print("   - Smart retry logic with adaptive backoff")
    print("   - Intelligent timeout handling")
    print("   - Automated error recovery")
    print("   - Graceful system degradation")
    print("   - Performance optimization")
    print("   - Resource monitoring")

if __name__ == "__main__":
    asyncio.run(demo_operational_improvements())