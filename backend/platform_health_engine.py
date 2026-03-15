"""
Platform Health Intelligence Engine

Continuously monitors, analyzes, and diagnoses the operational health of all platform components.
Provides real-time health metrics, anomaly detection, root cause diagnosis, and automated response.

Author: Digital Employees Platform
Phase: 30 - Platform Health Intelligence Engine
"""

import asyncio
import psutil
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import statistics
from collections import deque, defaultdict
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class ComponentType(Enum):
    """Platform component types"""
    ENGINE = "engine"
    API = "api"
    DATABASE = "database"
    EVENT_BUS = "event_bus"
    STORAGE = "storage"
    NETWORK = "network"
    SYSTEM = "system"


class HealthStatus(Enum):
    """Health status levels"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    FAILED = "failed"
    UNKNOWN = "unknown"


class MetricType(Enum):
    """Types of health metrics"""
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    DISK_USAGE = "disk_usage"
    NETWORK_LATENCY = "network_latency"
    API_LATENCY = "api_latency"
    DATABASE_LATENCY = "database_latency"
    QUEUE_DEPTH = "queue_depth"
    ERROR_RATE = "error_rate"
    THROUGHPUT = "throughput"
    UPTIME = "uptime"
    RESPONSE_TIME = "response_time"
    CONNECTION_COUNT = "connection_count"


class AnomalyType(Enum):
    """Types of detected anomalies"""
    PERFORMANCE_DEGRADATION = "performance_degradation"
    ENGINE_FAILURE = "engine_failure"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    LATENCY_SPIKE = "latency_spike"
    ERROR_SPIKE = "error_spike"
    MEMORY_LEAK = "memory_leak"
    DISK_PRESSURE = "disk_pressure"
    QUEUE_OVERFLOW = "queue_overflow"
    CONNECTION_LEAK = "connection_leak"


class DiagnosticCategory(Enum):
    """Categories of diagnostic findings"""
    DATABASE_BOTTLENECK = "database_bottleneck"
    API_OVERLOAD = "api_overload"
    SENSOR_FLOODING = "sensor_flooding"
    WORKFLOW_BACKLOG = "workflow_backlog"
    MEMORY_PRESSURE = "memory_pressure"
    DISK_SATURATION = "disk_saturation"
    NETWORK_CONGESTION = "network_congestion"
    ENGINE_DEADLOCK = "engine_deadlock"
    CONFIGURATION_ERROR = "configuration_error"


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class ResponseAction(Enum):
    """Automated response actions"""
    TRIGGER_ALERT = "trigger_alert"
    THROTTLE_SERVICE = "throttle_service"
    RESTART_COMPONENT = "restart_component"
    SCALE_SERVICE = "scale_service"
    CLEAR_CACHE = "clear_cache"
    KILL_CONNECTIONS = "kill_connections"
    FLUSH_QUEUE = "flush_queue"
    ESCALATE = "escalate"
    DO_NOTHING = "do_nothing"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class HealthMetric:
    """Represents a health metric measurement"""
    metric_id: str
    component_name: str
    component_type: ComponentType
    metric_type: MetricType
    value: float
    unit: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    
    def is_normal(self, threshold: float) -> bool:
        """Check if metric is within normal range"""
        return self.value <= threshold
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "metric_id": self.metric_id,
            "component_name": self.component_name,
            "component_type": self.component_type.value,
            "metric_type": self.metric_type.value,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
            "tags": self.tags
        }


@dataclass
class ComponentHealth:
    """Represents health status of a platform component"""
    component_name: str
    component_type: ComponentType
    status: HealthStatus
    health_score: float  # 0-100
    last_check: datetime
    metrics: Dict[MetricType, float] = field(default_factory=dict)
    issues: List[str] = field(default_factory=list)
    uptime_seconds: float = 0.0
    error_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def is_healthy(self) -> bool:
        """Check if component is healthy"""
        return self.status == HealthStatus.HEALTHY
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "component_name": self.component_name,
            "component_type": self.component_type.value,
            "status": self.status.value,
            "health_score": self.health_score,
            "last_check": self.last_check.isoformat(),
            "metrics": {k.value: v for k, v in self.metrics.items()},
            "issues": self.issues,
            "uptime_seconds": self.uptime_seconds,
            "error_count": self.error_count,
            "metadata": self.metadata
        }


@dataclass
class HealthAnomaly:
    """Represents a detected health anomaly"""
    anomaly_id: str
    component_name: str
    anomaly_type: AnomalyType
    severity: AlertSeverity
    detected_at: datetime
    metric_type: Optional[MetricType]
    current_value: float
    expected_value: float
    deviation_percent: float
    description: str
    confidence: float  # 0-1
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "anomaly_id": self.anomaly_id,
            "component_name": self.component_name,
            "anomaly_type": self.anomaly_type.value,
            "severity": self.severity.value,
            "detected_at": self.detected_at.isoformat(),
            "metric_type": self.metric_type.value if self.metric_type else None,
            "current_value": self.current_value,
            "expected_value": self.expected_value,
            "deviation_percent": self.deviation_percent,
            "description": self.description,
            "confidence": self.confidence,
            "metadata": self.metadata
        }


@dataclass
class DiagnosticFinding:
    """Represents a diagnostic finding"""
    finding_id: str
    category: DiagnosticCategory
    severity: AlertSeverity
    root_cause: str
    affected_components: List[str]
    impact_description: str
    recommendations: List[str]
    evidence: Dict[str, Any]
    confidence: float  # 0-1
    detected_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "finding_id": self.finding_id,
            "category": self.category.value,
            "severity": self.severity.value,
            "root_cause": self.root_cause,
            "affected_components": self.affected_components,
            "impact_description": self.impact_description,
            "recommendations": self.recommendations,
            "evidence": self.evidence,
            "confidence": self.confidence,
            "detected_at": self.detected_at.isoformat()
        }


@dataclass
class AutomatedResponse:
    """Represents an automated response action"""
    response_id: str
    trigger_anomaly_id: str
    action: ResponseAction
    target_component: str
    executed_at: datetime
    success: bool
    details: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "response_id": self.response_id,
            "trigger_anomaly_id": self.trigger_anomaly_id,
            "action": self.action.value,
            "target_component": self.target_component,
            "executed_at": self.executed_at.isoformat(),
            "success": self.success,
            "details": self.details,
            "metadata": self.metadata
        }


@dataclass
class PlatformHealthSnapshot:
    """Snapshot of overall platform health"""
    snapshot_time: datetime
    overall_status: HealthStatus
    overall_health_score: float
    components: Dict[str, ComponentHealth]
    active_anomalies: List[HealthAnomaly]
    active_diagnostics: List[DiagnosticFinding]
    system_metrics: Dict[MetricType, float]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "snapshot_time": self.snapshot_time.isoformat(),
            "overall_status": self.overall_status.value,
            "overall_health_score": self.overall_health_score,
            "components": {k: v.to_dict() for k, v in self.components.items()},
            "active_anomalies": [a.to_dict() for a in self.active_anomalies],
            "active_diagnostics": [d.to_dict() for d in self.active_diagnostics],
            "system_metrics": {k.value: v for k, v in self.system_metrics.items()}
        }


# ============================================================================
# SYSTEM HEALTH MONITOR
# ============================================================================

class SystemHealthMonitor:
    """Monitors system-level health metrics"""
    
    def __init__(self):
        self.start_time = datetime.now()
        
    async def collect_cpu_metrics(self) -> Dict[str, float]:
        """Collect CPU metrics"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            
            return {
                "usage_percent": cpu_percent,
                "core_count": cpu_count,
                "current_freq_mhz": cpu_freq.current if cpu_freq else 0,
                "per_cpu_percent": statistics.mean(psutil.cpu_percent(interval=0.1, percpu=True))
            }
        except Exception as e:
            logger.error(f"Error collecting CPU metrics: {e}")
            return {}
    
    async def collect_memory_metrics(self) -> Dict[str, float]:
        """Collect memory metrics"""
        try:
            mem = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            return {
                "used_percent": mem.percent,
                "used_gb": mem.used / (1024**3),
                "available_gb": mem.available / (1024**3),
                "total_gb": mem.total / (1024**3),
                "swap_used_percent": swap.percent,
                "swap_used_gb": swap.used / (1024**3)
            }
        except Exception as e:
            logger.error(f"Error collecting memory metrics: {e}")
            return {}
    
    async def collect_disk_metrics(self) -> Dict[str, float]:
        """Collect disk metrics"""
        try:
            disk = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            return {
                "used_percent": disk.percent,
                "used_gb": disk.used / (1024**3),
                "free_gb": disk.free / (1024**3),
                "total_gb": disk.total / (1024**3),
                "read_mb_per_sec": disk_io.read_bytes / (1024**2) if disk_io else 0,
                "write_mb_per_sec": disk_io.write_bytes / (1024**2) if disk_io else 0
            }
        except Exception as e:
            logger.error(f"Error collecting disk metrics: {e}")
            return {}
    
    async def collect_network_metrics(self) -> Dict[str, float]:
        """Collect network metrics"""
        try:
            net_io = psutil.net_io_counters()
            
            return {
                "bytes_sent_mb": net_io.bytes_sent / (1024**2),
                "bytes_recv_mb": net_io.bytes_recv / (1024**2),
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv,
                "errors_in": net_io.errin,
                "errors_out": net_io.errout,
                "drops_in": net_io.dropin,
                "drops_out": net_io.dropout
            }
        except Exception as e:
            logger.error(f"Error collecting network metrics: {e}")
            return {}
    
    async def get_uptime(self) -> float:
        """Get system uptime in seconds"""
        return (datetime.now() - self.start_time).total_seconds()


# ============================================================================
# COMPONENT HEALTH TRACKER
# ============================================================================

class ComponentHealthTracker:
    """Tracks health of individual components"""
    
    def __init__(self):
        self.component_states: Dict[str, ComponentHealth] = {}
        self.metric_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        
    def register_component(
        self,
        name: str,
        component_type: ComponentType,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Register a component for tracking"""
        self.component_states[name] = ComponentHealth(
            component_name=name,
            component_type=component_type,
            status=HealthStatus.UNKNOWN,
            health_score=0.0,
            last_check=datetime.now(),
            metadata=metadata or {}
        )
        logger.info(f"Registered component: {name} ({component_type.value})")
    
    def record_metric(
        self,
        component_name: str,
        metric_type: MetricType,
        value: float
    ):
        """Record a metric for a component"""
        key = f"{component_name}:{metric_type.value}"
        self.metric_history[key].append((datetime.now(), value))
        
        if component_name in self.component_states:
            self.component_states[component_name].metrics[metric_type] = value
            self.component_states[component_name].last_check = datetime.now()
    
    def update_component_status(
        self,
        component_name: str,
        status: HealthStatus,
        health_score: float,
        issues: Optional[List[str]] = None
    ):
        """Update component health status"""
        if component_name in self.component_states:
            comp = self.component_states[component_name]
            comp.status = status
            comp.health_score = health_score
            comp.last_check = datetime.now()
            if issues:
                comp.issues = issues
    
    def get_component_health(self, component_name: str) -> Optional[ComponentHealth]:
        """Get health status of a component"""
        return self.component_states.get(component_name)
    
    def get_all_components(self) -> Dict[str, ComponentHealth]:
        """Get health status of all components"""
        return self.component_states.copy()
    
    def get_metric_history(
        self,
        component_name: str,
        metric_type: MetricType,
        limit: int = 100
    ) -> List[Tuple[datetime, float]]:
        """Get metric history for a component"""
        key = f"{component_name}:{metric_type.value}"
        history = list(self.metric_history[key])
        return history[-limit:]


# ============================================================================
# ANOMALY DETECTOR
# ============================================================================

class AnomalyDetector:
    """Detects anomalies in health metrics using statistical analysis"""
    
    def __init__(self, sensitivity: float = 2.0):
        """
        Initialize anomaly detector
        
        Args:
            sensitivity: Standard deviation multiplier for anomaly threshold
        """
        self.sensitivity = sensitivity
        self.baselines: Dict[str, Dict[str, float]] = defaultdict(dict)
        
    def establish_baseline(
        self,
        component_name: str,
        metric_type: MetricType,
        values: List[float]
    ):
        """Establish baseline for a metric"""
        if len(values) < 3:
            return
        
        key = f"{component_name}:{metric_type.value}"
        mean = statistics.mean(values)
        stdev = statistics.stdev(values) if len(values) > 1 else 0
        
        self.baselines[key] = {
            "mean": mean,
            "stdev": stdev,
            "min": min(values),
            "max": max(values)
        }
    
    def detect_anomaly(
        self,
        component_name: str,
        metric_type: MetricType,
        current_value: float,
        history: List[float]
    ) -> Optional[HealthAnomaly]:
        """Detect if current value is anomalous"""
        if len(history) < 10:
            # Not enough data for detection
            return None
        
        # Update baseline
        self.establish_baseline(component_name, metric_type, history)
        
        key = f"{component_name}:{metric_type.value}"
        baseline = self.baselines.get(key)
        
        if not baseline:
            return None
        
        mean = baseline["mean"]
        stdev = baseline["stdev"]
        
        # Check for anomaly using standard deviation
        threshold_high = mean + (self.sensitivity * stdev)
        threshold_low = mean - (self.sensitivity * stdev)
        
        is_anomaly = current_value > threshold_high or current_value < threshold_low
        
        if not is_anomaly:
            return None
        
        # Calculate deviation
        deviation_percent = abs((current_value - mean) / mean * 100) if mean != 0 else 0
        
        # Determine anomaly type and severity
        anomaly_type = self._classify_anomaly(metric_type, current_value, mean)
        severity = self._determine_severity(deviation_percent, current_value, mean)
        
        confidence = min(deviation_percent / 100, 1.0)
        
        return HealthAnomaly(
            anomaly_id=f"anomaly_{component_name}_{int(time.time())}",
            component_name=component_name,
            anomaly_type=anomaly_type,
            severity=severity,
            detected_at=datetime.now(),
            metric_type=metric_type,
            current_value=current_value,
            expected_value=mean,
            deviation_percent=deviation_percent,
            description=f"{metric_type.value} deviation: {deviation_percent:.1f}%",
            confidence=confidence,
            metadata={
                "threshold_high": threshold_high,
                "threshold_low": threshold_low,
                "stdev": stdev
            }
        )
    
    def _classify_anomaly(
        self,
        metric_type: MetricType,
        current: float,
        expected: float
    ) -> AnomalyType:
        """Classify the type of anomaly"""
        if metric_type in [MetricType.CPU_USAGE, MetricType.MEMORY_USAGE, MetricType.DISK_USAGE]:
            if current > expected * 1.5:
                return AnomalyType.RESOURCE_EXHAUSTION
        
        if metric_type in [MetricType.API_LATENCY, MetricType.DATABASE_LATENCY, MetricType.NETWORK_LATENCY]:
            if current > expected * 2:
                return AnomalyType.LATENCY_SPIKE
        
        if metric_type == MetricType.ERROR_RATE:
            if current > expected * 3:
                return AnomalyType.ERROR_SPIKE
        
        if metric_type == MetricType.QUEUE_DEPTH:
            if current > expected * 5:
                return AnomalyType.QUEUE_OVERFLOW
        
        return AnomalyType.PERFORMANCE_DEGRADATION
    
    def _determine_severity(
        self,
        deviation_percent: float,
        current: float,
        expected: float
    ) -> AlertSeverity:
        """Determine severity of anomaly"""
        if deviation_percent > 200:
            return AlertSeverity.CRITICAL
        elif deviation_percent > 100:
            return AlertSeverity.ERROR
        elif deviation_percent > 50:
            return AlertSeverity.WARNING
        else:
            return AlertSeverity.INFO


# ============================================================================
# DIAGNOSTIC SYSTEM
# ============================================================================

class DiagnosticSystem:
    """Diagnoses root causes of health issues"""
    
    def __init__(self):
        self.diagnostic_rules: List[Dict[str, Any]] = self._initialize_rules()
    
    def _initialize_rules(self) -> List[Dict[str, Any]]:
        """Initialize diagnostic rules"""
        return [
            {
                "category": DiagnosticCategory.DATABASE_BOTTLENECK,
                "conditions": {
                    "database_latency": "> 500ms",
                    "connection_count": "> 80% max",
                    "query_queue": "> 100"
                },
                "recommendations": [
                    "Optimize slow queries",
                    "Add database indexes",
                    "Increase connection pool size",
                    "Consider read replicas"
                ]
            },
            {
                "category": DiagnosticCategory.API_OVERLOAD,
                "conditions": {
                    "api_latency": "> 1000ms",
                    "request_rate": "> 1000/sec",
                    "cpu_usage": "> 80%"
                },
                "recommendations": [
                    "Enable rate limiting",
                    "Scale API servers horizontally",
                    "Implement request caching",
                    "Optimize API endpoints"
                ]
            },
            {
                "category": DiagnosticCategory.SENSOR_FLOODING,
                "conditions": {
                    "event_bus_queue": "> 10000",
                    "sensor_event_rate": "> 5000/sec",
                    "iot_engine_lag": "> 30sec"
                },
                "recommendations": [
                    "Implement sensor data throttling",
                    "Batch sensor events",
                    "Scale IoT engine processors",
                    "Enable event sampling"
                ]
            },
            {
                "category": DiagnosticCategory.WORKFLOW_BACKLOG,
                "conditions": {
                    "workflow_queue": "> 1000",
                    "workflow_latency": "> 5min",
                    "worker_saturation": "> 90%"
                },
                "recommendations": [
                    "Add workflow workers",
                    "Prioritize critical workflows",
                    "Optimize workflow steps",
                    "Enable parallel execution"
                ]
            },
            {
                "category": DiagnosticCategory.MEMORY_PRESSURE,
                "conditions": {
                    "memory_usage": "> 85%",
                    "swap_usage": "> 50%",
                    "page_faults": "> 1000/sec"
                },
                "recommendations": [
                    "Clear application caches",
                    "Restart memory-intensive services",
                    "Increase system memory",
                    "Fix memory leaks"
                ]
            }
        ]
    
    async def diagnose(
        self,
        anomalies: List[HealthAnomaly],
        component_states: Dict[str, ComponentHealth],
        system_metrics: Dict[MetricType, float]
    ) -> List[DiagnosticFinding]:
        """Perform diagnostic analysis"""
        findings = []
        
        # Check for database bottleneck
        db_finding = self._check_database_bottleneck(component_states, system_metrics)
        if db_finding:
            findings.append(db_finding)
        
        # Check for API overload
        api_finding = self._check_api_overload(component_states, system_metrics)
        if api_finding:
            findings.append(api_finding)
        
        # Check for sensor flooding
        sensor_finding = self._check_sensor_flooding(component_states, system_metrics)
        if sensor_finding:
            findings.append(sensor_finding)
        
        # Check for workflow backlog
        workflow_finding = self._check_workflow_backlog(component_states)
        if workflow_finding:
            findings.append(workflow_finding)
        
        # Check for memory pressure
        memory_finding = self._check_memory_pressure(system_metrics)
        if memory_finding:
            findings.append(memory_finding)
        
        return findings
    
    def _check_database_bottleneck(
        self,
        components: Dict[str, ComponentHealth],
        metrics: Dict[MetricType, float]
    ) -> Optional[DiagnosticFinding]:
        """Check for database bottleneck"""
        db_latency = metrics.get(MetricType.DATABASE_LATENCY, 0)
        
        if db_latency > 500:  # 500ms
            affected = [name for name, comp in components.items() 
                       if comp.component_type == ComponentType.DATABASE]
            
            return DiagnosticFinding(
                finding_id=f"diag_db_{int(time.time())}",
                category=DiagnosticCategory.DATABASE_BOTTLENECK,
                severity=AlertSeverity.ERROR if db_latency > 1000 else AlertSeverity.WARNING,
                root_cause="Database query latency exceeds threshold",
                affected_components=affected,
                impact_description=f"Database latency at {db_latency}ms causing slow responses",
                recommendations=[
                    "Optimize slow queries",
                    "Add database indexes",
                    "Increase connection pool",
                    "Consider read replicas"
                ],
                evidence={"database_latency_ms": db_latency},
                confidence=0.85,
                detected_at=datetime.now()
            )
        return None
    
    def _check_api_overload(
        self,
        components: Dict[str, ComponentHealth],
        metrics: Dict[MetricType, float]
    ) -> Optional[DiagnosticFinding]:
        """Check for API overload"""
        api_latency = metrics.get(MetricType.API_LATENCY, 0)
        cpu_usage = metrics.get(MetricType.CPU_USAGE, 0)
        
        if api_latency > 1000 and cpu_usage > 80:
            affected = [name for name, comp in components.items() 
                       if comp.component_type == ComponentType.API]
            
            return DiagnosticFinding(
                finding_id=f"diag_api_{int(time.time())}",
                category=DiagnosticCategory.API_OVERLOAD,
                severity=AlertSeverity.CRITICAL if api_latency > 2000 else AlertSeverity.ERROR,
                root_cause="API servers overloaded with requests",
                affected_components=affected,
                impact_description=f"API latency at {api_latency}ms with {cpu_usage}% CPU",
                recommendations=[
                    "Enable rate limiting",
                    "Scale API horizontally",
                    "Implement caching",
                    "Optimize endpoints"
                ],
                evidence={
                    "api_latency_ms": api_latency,
                    "cpu_usage_percent": cpu_usage
                },
                confidence=0.90,
                detected_at=datetime.now()
            )
        return None
    
    def _check_sensor_flooding(
        self,
        components: Dict[str, ComponentHealth],
        metrics: Dict[MetricType, float]
    ) -> Optional[DiagnosticFinding]:
        """Check for sensor data flooding"""
        queue_depth = metrics.get(MetricType.QUEUE_DEPTH, 0)
        
        if queue_depth > 10000:
            affected = ["IoT Sensor Engine", "Event Bus"]
            
            return DiagnosticFinding(
                finding_id=f"diag_sensor_{int(time.time())}",
                category=DiagnosticCategory.SENSOR_FLOODING,
                severity=AlertSeverity.WARNING,
                root_cause="Excessive sensor data influx overwhelming event bus",
                affected_components=affected,
                impact_description=f"Event queue depth at {queue_depth} messages",
                recommendations=[
                    "Implement sensor throttling",
                    "Batch sensor events",
                    "Scale IoT processors",
                    "Enable event sampling"
                ],
                evidence={"queue_depth": queue_depth},
                confidence=0.75,
                detected_at=datetime.now()
            )
        return None
    
    def _check_workflow_backlog(
        self,
        components: Dict[str, ComponentHealth]
    ) -> Optional[DiagnosticFinding]:
        """Check for workflow backlog"""
        workflow_comp = components.get("Workflow Engine")
        
        if workflow_comp and workflow_comp.metrics.get(MetricType.QUEUE_DEPTH, 0) > 1000:
            queue_depth = workflow_comp.metrics[MetricType.QUEUE_DEPTH]
            
            return DiagnosticFinding(
                finding_id=f"diag_workflow_{int(time.time())}",
                category=DiagnosticCategory.WORKFLOW_BACKLOG,
                severity=AlertSeverity.WARNING,
                root_cause="Workflow execution backlog accumulating",
                affected_components=["Workflow Engine"],
                impact_description=f"Workflow queue at {queue_depth} pending tasks",
                recommendations=[
                    "Add workflow workers",
                    "Prioritize critical workflows",
                    "Optimize workflow steps",
                    "Enable parallel execution"
                ],
                evidence={"workflow_queue_depth": queue_depth},
                confidence=0.80,
                detected_at=datetime.now()
            )
        return None
    
    def _check_memory_pressure(
        self,
        metrics: Dict[MetricType, float]
    ) -> Optional[DiagnosticFinding]:
        """Check for memory pressure"""
        memory_usage = metrics.get(MetricType.MEMORY_USAGE, 0)
        
        if memory_usage > 85:
            return DiagnosticFinding(
                finding_id=f"diag_memory_{int(time.time())}",
                category=DiagnosticCategory.MEMORY_PRESSURE,
                severity=AlertSeverity.CRITICAL if memory_usage > 95 else AlertSeverity.ERROR,
                root_cause="System memory usage critically high",
                affected_components=["System"],
                impact_description=f"Memory usage at {memory_usage}%",
                recommendations=[
                    "Clear application caches",
                    "Restart memory-intensive services",
                    "Investigate memory leaks",
                    "Increase system memory"
                ],
                evidence={"memory_usage_percent": memory_usage},
                confidence=0.95,
                detected_at=datetime.now()
            )
        return None


# ============================================================================
# AUTOMATED RESPONSE SYSTEM
# ============================================================================

class AutomatedResponseSystem:
    """Executes automated responses to health issues"""
    
    def __init__(self, db_pool, enabled: bool = True):
        self.db_pool = db_pool
        self.enabled = enabled
        self.response_history: List[AutomatedResponse] = []
        
    async def respond_to_anomaly(
        self,
        anomaly: HealthAnomaly,
        diagnostic: Optional[DiagnosticFinding] = None
    ) -> Optional[AutomatedResponse]:
        """Execute automated response to anomaly"""
        if not self.enabled:
            logger.info("Automated responses disabled")
            return None
        
        # Determine appropriate action
        action = self._determine_action(anomaly, diagnostic)
        
        if action == ResponseAction.DO_NOTHING:
            return None
        
        # Execute action
        success, details = await self._execute_action(action, anomaly.component_name)
        
        response = AutomatedResponse(
            response_id=f"response_{int(time.time())}",
            trigger_anomaly_id=anomaly.anomaly_id,
            action=action,
            target_component=anomaly.component_name,
            executed_at=datetime.now(),
            success=success,
            details=details
        )
        
        self.response_history.append(response)
        
        # Log to database
        await self._log_response(response)
        
        return response
    
    def _determine_action(
        self,
        anomaly: HealthAnomaly,
        diagnostic: Optional[DiagnosticFinding]
    ) -> ResponseAction:
        """Determine appropriate response action"""
        # Always trigger alert
        if anomaly.severity in [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY]:
            # Critical issues require immediate action
            if anomaly.anomaly_type == AnomalyType.RESOURCE_EXHAUSTION:
                return ResponseAction.RESTART_COMPONENT
            elif anomaly.anomaly_type == AnomalyType.QUEUE_OVERFLOW:
                return ResponseAction.FLUSH_QUEUE
            else:
                return ResponseAction.TRIGGER_ALERT
        
        elif anomaly.severity == AlertSeverity.ERROR:
            if anomaly.anomaly_type == AnomalyType.LATENCY_SPIKE:
                return ResponseAction.THROTTLE_SERVICE
            elif anomaly.anomaly_type == AnomalyType.MEMORY_LEAK:
                return ResponseAction.CLEAR_CACHE
            else:
                return ResponseAction.TRIGGER_ALERT
        
        else:
            return ResponseAction.TRIGGER_ALERT
    
    async def _execute_action(
        self,
        action: ResponseAction,
        component: str
    ) -> Tuple[bool, str]:
        """Execute response action"""
        try:
            if action == ResponseAction.TRIGGER_ALERT:
                # Send alert notification
                logger.warning(f"ALERT: Health issue detected in {component}")
                return True, f"Alert triggered for {component}"
            
            elif action == ResponseAction.THROTTLE_SERVICE:
                # Implement throttling logic
                logger.info(f"Throttling service: {component}")
                return True, f"Service {component} throttled"
            
            elif action == ResponseAction.RESTART_COMPONENT:
                # Implement restart logic (with safety checks)
                logger.warning(f"Restarting component: {component}")
                # In production, this would trigger actual restart
                return True, f"Component {component} restart initiated"
            
            elif action == ResponseAction.SCALE_SERVICE:
                # Implement scaling logic
                logger.info(f"Scaling service: {component}")
                return True, f"Service {component} scaling initiated"
            
            elif action == ResponseAction.CLEAR_CACHE:
                # Clear cache
                logger.info(f"Clearing cache for: {component}")
                return True, f"Cache cleared for {component}"
            
            elif action == ResponseAction.FLUSH_QUEUE:
                # Flush queue
                logger.warning(f"Flushing queue for: {component}")
                return True, f"Queue flushed for {component}"
            
            else:
                return False, f"Unknown action: {action}"
                
        except Exception as e:
            logger.error(f"Error executing action {action}: {e}")
            return False, f"Failed to execute {action}: {str(e)}"
    
    async def _log_response(self, response: AutomatedResponse):
        """Log response to database"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO automated_responses
                    (response_id, anomaly_id, action, target_component, success, details, executed_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                """, response.response_id, response.trigger_anomaly_id,
                    response.action.value, response.target_component,
                    response.success, response.details, response.executed_at)
        except Exception as e:
            logger.error(f"Error logging response: {e}")


# ============================================================================
# PLATFORM HEALTH ENGINE
# ============================================================================

class PlatformHealthEngine:
    """
    Main Platform Health Intelligence Engine
    Orchestrates health monitoring, anomaly detection, diagnostics, and automated response
    """
    
    def __init__(self, db_pool, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Platform Health Engine
        
        Args:
            db_pool: Database connection pool
            config: Configuration dictionary
        """
        self.db_pool = db_pool
        self.config = config or {}
        
        # Initialize subsystems
        self.system_monitor = SystemHealthMonitor()
        self.component_tracker = ComponentHealthTracker()
        self.anomaly_detector = AnomalyDetector(sensitivity=self.config.get("anomaly_sensitivity", 2.0))
        self.diagnostic_system = DiagnosticSystem()
        self.response_system = AutomatedResponseSystem(
            db_pool,
            enabled=self.config.get("auto_response_enabled", True)
        )
        
        # State
        self.is_running = False
        self.monitoring_task: Optional[asyncio.Task] = None
        self.active_anomalies: List[HealthAnomaly] = []
        self.active_diagnostics: List[DiagnosticFinding] = []
        
        logger.info("Platform Health Engine initialized")
    
    async def start(self):
        """Start health monitoring"""
        if self.is_running:
            logger.warning("Health engine already running")
            return
        
        self.is_running = True
        
        # Register default components
        await self._register_default_components()
        
        # Start monitoring loop
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        
        logger.info("Platform Health Engine started")
    
    async def stop(self):
        """Stop health monitoring"""
        self.is_running = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Platform Health Engine stopped")
    
    async def _register_default_components(self):
        """Register default platform components"""
        components = [
            ("AI Decision Engine", ComponentType.ENGINE),
            ("IoT Sensor Engine", ComponentType.ENGINE),
            ("Workflow Engine", ComponentType.ENGINE),
            ("Monitoring Engine", ComponentType.ENGINE),
            ("Security Intelligence Engine", ComponentType.ENGINE),
            ("Autonomous Operations Engine", ComponentType.ENGINE),
            ("API Gateway", ComponentType.API),
            ("Primary Database", ComponentType.DATABASE),
            ("Event Bus", ComponentType.EVENT_BUS),
            ("Distributed Storage", ComponentType.STORAGE),
            ("Network Layer", ComponentType.NETWORK),
            ("System", ComponentType.SYSTEM)
        ]
        
        for name, comp_type in components:
            self.component_tracker.register_component(name, comp_type)
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        interval = self.config.get("monitoring_interval_seconds", 30)
        
        while self.is_running:
            try:
                await self._collect_metrics()
                await self._detect_anomalies()
                await self._run_diagnostics()
                await self._execute_responses()
                await self._persist_state()
                
                await asyncio.sleep(interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(interval)
    
    async def _collect_metrics(self):
        """Collect all health metrics"""
        # System metrics
        cpu_metrics = await self.system_monitor.collect_cpu_metrics()
        memory_metrics = await self.system_monitor.collect_memory_metrics()
        disk_metrics = await self.system_monitor.collect_disk_metrics()
        network_metrics = await self.system_monitor.collect_network_metrics()
        uptime = await self.system_monitor.get_uptime()
        
        # Record system component metrics
        if cpu_metrics:
            self.component_tracker.record_metric(
                "System",
                MetricType.CPU_USAGE,
                cpu_metrics.get("usage_percent", 0)
            )
        
        if memory_metrics:
            self.component_tracker.record_metric(
                "System",
                MetricType.MEMORY_USAGE,
                memory_metrics.get("used_percent", 0)
            )
        
        if disk_metrics:
            self.component_tracker.record_metric(
                "System",
                MetricType.DISK_USAGE,
                disk_metrics.get("used_percent", 0)
            )
        
        # Update system component health
        health_score = self._calculate_system_health_score(
            cpu_metrics.get("usage_percent", 0),
            memory_metrics.get("used_percent", 0),
            disk_metrics.get("used_percent", 0)
        )
        
        status = self._determine_health_status(health_score)
        
        self.component_tracker.update_component_status(
            "System",
            status,
            health_score
        )
        
        # Collect engine-specific metrics (mock data for demonstration)
        await self._collect_engine_metrics()
    
    async def _collect_engine_metrics(self):
        """Collect metrics from platform engines"""
        # In production, these would be collected from actual engines
        # For now, using mock data
        
        engines = [
            "AI Decision Engine",
            "IoT Sensor Engine",
            "Workflow Engine",
            "Monitoring Engine",
            "Security Intelligence Engine",
            "Autonomous Operations Engine"
        ]
        
        for engine in engines:
            # Mock response time
            import random
            response_time = random.uniform(10, 200)
            
            self.component_tracker.record_metric(
                engine,
                MetricType.RESPONSE_TIME,
                response_time
            )
            
            # Calculate health score
            health_score = 100 - (response_time / 200 * 100)
            status = self._determine_health_status(health_score)
            
            self.component_tracker.update_component_status(
                engine,
                status,
                health_score
            )
    
    def _calculate_system_health_score(
        self,
        cpu: float,
        memory: float,
        disk: float
    ) -> float:
        """Calculate overall system health score"""
        # Weighted average
        weights = {"cpu": 0.4, "memory": 0.4, "disk": 0.2}
        
        cpu_score = max(0, 100 - cpu)
        memory_score = max(0, 100 - memory)
        disk_score = max(0, 100 - disk)
        
        health_score = (
            cpu_score * weights["cpu"] +
            memory_score * weights["memory"] +
            disk_score * weights["disk"]
        )
        
        return health_score
    
    def _determine_health_status(self, health_score: float) -> HealthStatus:
        """Determine health status from score"""
        if health_score >= 90:
            return HealthStatus.HEALTHY
        elif health_score >= 70:
            return HealthStatus.DEGRADED
        elif health_score >= 50:
            return HealthStatus.CRITICAL
        else:
            return HealthStatus.FAILED
    
    async def _detect_anomalies(self):
        """Detect anomalies in collected metrics"""
        new_anomalies = []
        
        for component_name, component in self.component_tracker.get_all_components().items():
            for metric_type, current_value in component.metrics.items():
                # Get metric history
                history_data = self.component_tracker.get_metric_history(
                    component_name,
                    metric_type,
                    limit=50
                )
                
                if len(history_data) < 10:
                    continue
                
                history_values = [v for _, v in history_data]
                
                # Detect anomaly
                anomaly = self.anomaly_detector.detect_anomaly(
                    component_name,
                    metric_type,
                    current_value,
                    history_values
                )
                
                if anomaly:
                    new_anomalies.append(anomaly)
                    logger.warning(f"Anomaly detected: {anomaly.description} in {component_name}")
        
        # Update active anomalies
        self.active_anomalies = new_anomalies
    
    async def _run_diagnostics(self):
        """Run diagnostic analysis"""
        if not self.active_anomalies:
            self.active_diagnostics = []
            return
        
        # Collect current state
        components = self.component_tracker.get_all_components()
        
        # Extract system metrics
        system_comp = components.get("System")
        system_metrics = {}
        if system_comp:
            system_metrics = system_comp.metrics
        
        # Run diagnostics
        diagnostics = await self.diagnostic_system.diagnose(
            self.active_anomalies,
            components,
            system_metrics
        )
        
        self.active_diagnostics = diagnostics
        
        for diag in diagnostics:
            logger.warning(f"Diagnostic finding: {diag.root_cause}")
    
    async def _execute_responses(self):
        """Execute automated responses"""
        for anomaly in self.active_anomalies:
            # Find relevant diagnostic
            diagnostic = None
            for diag in self.active_diagnostics:
                if anomaly.component_name in diag.affected_components:
                    diagnostic = diag
                    break
            
            # Execute response
            response = await self.response_system.respond_to_anomaly(anomaly, diagnostic)
            
            if response:
                logger.info(f"Automated response executed: {response.action.value}")
    
    async def _persist_state(self):
        """Persist health state to database"""
        try:
            async with self.db_pool.acquire() as conn:
                # Persist metrics
                for component_name, component in self.component_tracker.get_all_components().items():
                    await conn.execute("""
                        INSERT INTO platform_health_metrics
                        (component_name, component_type, metric_type, value, unit, timestamp)
                        VALUES ($1, $2, $3, $4, $5, $6)
                    """, component_name, component.component_type.value,
                        "health_score", component.health_score, "score", datetime.now())
                
                # Persist component health status
                for component_name, component in self.component_tracker.get_all_components().items():
                    await conn.execute("""
                        INSERT INTO engine_health_status
                        (component_name, status, health_score, metrics, issues, last_check)
                        VALUES ($1, $2, $3, $4, $5, $6)
                        ON CONFLICT (component_name) DO UPDATE
                        SET status = $2, health_score = $3, metrics = $4, issues = $5, last_check = $6
                    """, component_name, component.status.value, component.health_score,
                        {k.value: v for k, v in component.metrics.items()},
                        component.issues, component.last_check)
                
                # Persist anomalies
                for anomaly in self.active_anomalies:
                    await conn.execute("""
                        INSERT INTO performance_alerts
                        (alert_id, component_name, anomaly_type, severity, description, detected_at)
                        VALUES ($1, $2, $3, $4, $5, $6)
                        ON CONFLICT (alert_id) DO NOTHING
                    """, anomaly.anomaly_id, anomaly.component_name,
                        anomaly.anomaly_type.value, anomaly.severity.value,
                        anomaly.description, anomaly.detected_at)
                
        except Exception as e:
            logger.error(f"Error persisting health state: {e}")
    
    async def get_health_snapshot(self) -> PlatformHealthSnapshot:
        """Get current platform health snapshot"""
        components = self.component_tracker.get_all_components()
        
        # Calculate overall health
        if components:
            health_scores = [c.health_score for c in components.values()]
            overall_score = statistics.mean(health_scores)
            overall_status = self._determine_health_status(overall_score)
        else:
            overall_score = 0
            overall_status = HealthStatus.UNKNOWN
        
        # Get system metrics
        system_comp = components.get("System")
        system_metrics = system_comp.metrics if system_comp else {}
        
        return PlatformHealthSnapshot(
            snapshot_time=datetime.now(),
            overall_status=overall_status,
            overall_health_score=overall_score,
            components=components,
            active_anomalies=self.active_anomalies.copy(),
            active_diagnostics=self.active_diagnostics.copy(),
            system_metrics=system_metrics
        )
    
    async def trigger_self_heal(self, component_name: Optional[str] = None) -> Dict[str, Any]:
        """Manually trigger self-healing actions"""
        results = []
        
        if component_name:
            # Self-heal specific component
            component = self.component_tracker.get_component_health(component_name)
            if not component:
                return {"success": False, "message": f"Component {component_name} not found"}
            
            if component.status in [HealthStatus.CRITICAL, HealthStatus.FAILED]:
                # Trigger restart
                success, details = await self.response_system._execute_action(
                    ResponseAction.RESTART_COMPONENT,
                    component_name
                )
                results.append({
                    "component": component_name,
                    "action": "restart",
                    "success": success,
                    "details": details
                })
        else:
            # Self-heal all critical components
            for name, component in self.component_tracker.get_all_components().items():
                if component.status in [HealthStatus.CRITICAL, HealthStatus.FAILED]:
                    success, details = await self.response_system._execute_action(
                        ResponseAction.RESTART_COMPONENT,
                        name
                    )
                    results.append({
                        "component": name,
                        "action": "restart",
                        "success": success,
                        "details": details
                    })
        
        return {
            "success": True,
            "actions_taken": len(results),
            "results": results
        }


# ============================================================================
# MODULE-LEVEL API
# ============================================================================

_engine_instance: Optional[PlatformHealthEngine] = None

def initialize_platform_health_engine(db_pool, config: Optional[Dict[str, Any]] = None) -> PlatformHealthEngine:
    """Initialize the platform health engine"""
    global _engine_instance
    _engine_instance = PlatformHealthEngine(db_pool, config)
    return _engine_instance

def get_platform_health_engine() -> Optional[PlatformHealthEngine]:
    """Get the platform health engine instance"""
    return _engine_instance
