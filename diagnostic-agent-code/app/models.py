"""Pydantic models for Diagnostic Agent"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class Severity(str, Enum):
    """Incident severity levels"""
    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class IncidentType(str, Enum):
    """Incident trigger types"""
    ALERT = "alert"
    MANUAL = "manual"
    SCHEDULED = "scheduled"


class AnomalyType(str, Enum):
    """Anomaly detection types"""
    ERROR_PATTERN = "error_pattern"
    TEMPORAL = "temporal"
    CORRELATION = "correlation"
    THRESHOLD = "threshold"


class EventRole(str, Enum):
    """Event role in correlation chain"""
    ROOT_CAUSE = "root_cause"
    CONTRIBUTING = "contributing"
    EFFECT = "effect"
    SYMPTOM = "symptom"


# Input Models

class Trigger(BaseModel):
    """Incident trigger information"""
    type: IncidentType
    source: str
    severity: Severity
    message: str


class TimeWindow(BaseModel):
    """Time window for log analysis"""
    start: datetime
    end: datetime
    duration_hours: float = Field(ge=0, le=24)


class Context(BaseModel):
    """Analysis context"""
    time_window: TimeWindow
    services: List[str] = Field(default_factory=list)
    nodes: List[str] = Field(default_factory=list)
    components: Dict[str, List[str]] = Field(default_factory=dict)


class LogSource(BaseModel):
    """Log source information"""
    service: str
    component: str
    node: str
    format: str  # "text" or "json"
    lines: int
    data: str


class MetricSource(BaseModel):
    """Metric source information"""
    service: str
    metric: str
    data_points: int
    data: str


class DiagnosticRequest(BaseModel):
    """Main diagnostic request"""
    incident_id: str = Field(..., description="Unique incident identifier")
    trigger: Trigger
    context: Context
    logs: List[LogSource] = Field(default_factory=list)
    metrics: List[MetricSource] = Field(default_factory=list)


# Output Models

class EvidenceItem(BaseModel):
    """Evidence item for anomaly"""
    log_line: str
    timestamp: datetime
    relevance: float = Field(ge=0, le=1)


class Anomaly(BaseModel):
    """Detected anomaly"""
    anomaly_id: str
    type: AnomalyType
    description: str
    severity: Severity
    services_affected: List[str]
    time_range: Dict[str, datetime]
    evidence: List[EvidenceItem] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)


class CorrelationEvent(BaseModel):
    """Event in correlation chain"""
    anomaly_id: str
    role: EventRole
    timestamp: datetime
    confidence: float = Field(ge=0, le=1)


class Correlation(BaseModel):
    """Correlation between anomalies"""
    chain_id: str
    description: str
    events: List[CorrelationEvent]
    overall_confidence: float = Field(ge=0, le=1)
    hypothesis: str


class Recommendations(BaseModel):
    """Recommendations after diagnosis"""
    immediate_actions: List[str] = Field(default_factory=list)
    next_agent: Optional[str] = None
    escalation_required: bool = False
    escalation_reason: Optional[str] = None


class DiagnosisSummary(BaseModel):
    """Summary of diagnosis"""
    primary_issue: str
    severity: Severity
    confidence: float = Field(ge=0, le=1)
    affected_services: List[str]
    affected_nodes: List[str]
    estimated_impact: str


class DiagnosisMetadata(BaseModel):
    """Metadata about diagnosis execution"""
    processing_time_ms: int
    tokens_used: int
    model_used: str
    version: str = "1.0"


class DiagnosisResponse(BaseModel):
    """Complete diagnosis response"""
    diagnosis_id: str
    timestamp: datetime
    incident_id: str
    summary: DiagnosisSummary
    anomalies: List[Anomaly]
    correlations: List[Correlation]
    recommendations: Recommendations
    metadata: DiagnosisMetadata


# Streaming Models

class DiagnosticUpdate(BaseModel):
    """Streaming update during diagnosis"""
    update_type: str  # "progress", "anomaly_detected", "correlation_found", "complete"
    message: str
    progress: float = Field(ge=0, le=1)
    timestamp: datetime
    
    # Optional data based on update type
    anomaly: Optional[Anomaly] = None
    correlation: Optional[Correlation] = None
    diagnosis: Optional[DiagnosisResponse] = None


# Internal Models

class NormalizedLog(BaseModel):
    """Normalized log entry"""
    timestamp: datetime
    level: str
    service: str
    component: str
    node: str
    message: str
    raw: str
    sanitized: bool = True


class ProcessingStage(str, Enum):
    """Processing stages for progress tracking"""
    LOG_NORMALIZATION = "log_normalization"
    CONTEXT_BUILDING = "context_building"
    ANOMALY_DETECTION = "anomaly_detection"
    CORRELATION = "correlation"
    CONFIDENCE_SCORING = "confidence_scoring"
    COMPLETE = "complete"
