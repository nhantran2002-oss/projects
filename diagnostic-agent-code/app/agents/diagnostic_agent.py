"""Main diagnostic agent orchestration"""

import uuid
import time
from datetime import datetime
from typing import AsyncGenerator, Dict, Any, List
import structlog

from app.models import (
    DiagnosticRequest, 
    DiagnosisResponse, 
    DiagnosisSummary,
    Recommendations,
    DiagnosisMetadata,
    NormalizedLog,
    ProcessingStage,
    Severity
)
from app.agents.log_normalizer import LogNormalizer
from app.agents.context_builder import ContextBuilder
from app.agents.anomaly_detector import AnomalyDetector
from app.agents.correlation_engine import CorrelationEngine
from app.agents.confidence_scorer import ConfidenceScorer
from app.services.gemini_client import GeminiClient
from app.services.llm_service import FallbackLLMService
from app.config import settings

logger = structlog.get_logger(__name__)


class DiagnosticAgent:
    """Main diagnostic agent orchestrator"""
    
    def __init__(self):
        self.logger = logger.bind(component="DiagnosticAgent")
        
        # Initialize services
        self.normalizer = LogNormalizer()
        self.context_builder = ContextBuilder()
        
        # Initialize LLM clients with fallback
        try:
            gemini_client = GeminiClient()
            self.llm_service = gemini_client
            self.logger.info("initialized_primary_model", model="gemini-1.5-pro")
        except Exception as e:
            self.logger.warning(
                "failed_to_initialize_gemini",
                error=str(e),
                "using_fallback"
            )
            # Would initialize GPT-4o as fallback here
            self.llm_service = None
        
        self.anomaly_detector = AnomalyDetector(self.llm_service)
        self.correlation_engine = CorrelationEngine(self.llm_service)
        self.confidence_scorer = ConfidenceScorer()
    
    async def run(self, request: DiagnosticRequest) -> DiagnosisResponse:
        """
        Execute full diagnostic pipeline
        
        Args:
            request: Diagnostic request with logs and context
        
        Returns:
            Complete diagnosis response
        """
        start_time = time.time()
        diagnosis_id = str(uuid.uuid4())
        
        self.logger.info(
            "diagnosis_started",
            diagnosis_id=diagnosis_id,
            incident_id=request.incident_id
        )
        
        try:
            # Stage 1: Log Normalization
            normalized_logs = await self._normalize_logs(request)
            
            # Stage 2: Context Building
            context = self.context_builder.build_context(request, normalized_logs)
            
            # Stage 3: Anomaly Detection
            anomalies = await self.anomaly_detector.detect(context)
            
            # Stage 4: Correlation
            correlations = await self.correlation_engine.correlate(anomalies)
            
            # Stage 5: Confidence Scoring
            scored_correlations = self.confidence_scorer.score_all(correlations)
            
            # Build response
            processing_time = int((time.time() - start_time) * 1000)
            
            response = DiagnosisResponse(
                diagnosis_id=diagnosis_id,
                timestamp=datetime.utcnow(),
                incident_id=request.incident_id,
                summary=self._build_summary(request, anomalies, scored_correlations),
                anomalies=anomalies[:settings.max_anomalies_to_return],
                correlations=scored_correlations[:settings.max_correlations_to_return],
                recommendations=self._build_recommendations(anomalies, scored_correlations),
                metadata=DiagnosisMetadata(
                    processing_time_ms=processing_time,
                    tokens_used=self._estimate_tokens_used(context),
                    model_used=settings.primary_model,
                    version=settings.app_version
                )
            )
            
            self.logger.info(
                "diagnosis_completed",
                diagnosis_id=diagnosis_id,
                processing_time_ms=processing_time,
                anomalies_found=len(anomalies),
                correlations_found=len(scored_correlations)
            )
            
            return response
            
        except Exception as e:
            self.logger.error(
                "diagnosis_failed",
                diagnosis_id=diagnosis_id,
                error=str(e),
                exc_info=True
            )
            raise
    
    async def run_stream(self, request: DiagnosticRequest) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Execute diagnostic pipeline with streaming updates
        
        Yields:
            Progress updates with optional data
        """
        diagnosis_id = str(uuid.uuid4())
        
        # Stage 1: Log Normalization (0-20%)
        yield self._progress_update(
            type="stage_started",
            message="Normalizing logs from infrastructure sources",
            progress=0.0,
            stage=ProcessingStage.LOG_NORMALIZATION
        )
        
        normalized_logs = await self._normalize_logs(request)
        
        yield self._progress_update(
            type="stage_completed",
            message=f"Normalized {len(normalized_logs)} log entries",
            progress=0.2,
            stage=ProcessingStage.LOG_NORMALIZATION
        )
        
        # Stage 2: Context Building (20-30%)
        yield self._progress_update(
            type="stage_started",
            message="Building optimized context for analysis",
            progress=0.2,
            stage=ProcessingStage.CONTEXT_BUILDING
        )
        
        context = self.context_builder.build_context(request, normalized_logs)
        
        yield self._progress_update(
            type="stage_completed",
            message="Context built successfully",
            progress=0.3,
            stage=ProcessingStage.CONTEXT_BUILDING
        )
        
        # Stage 3: Anomaly Detection (30-60%)
        yield self._progress_update(
            type="stage_started",
            message="Detecting anomalies in log data",
            progress=0.3,
            stage=ProcessingStage.ANOMALY_DETECTION
        )
        
        # Stream anomalies as detected
        anomalies = []
        # Note: Full streaming would require modifying AnomalyDetector
        anomalies = await self.anomaly_detector.detect(context)
        
        for i, anomaly in enumerate(anomalies):
            yield {
                "type": "anomaly_detected",
                "message": f"Detected anomaly: {anomaly.description[:100]}",
                "progress": 0.3 + (i + 1) * 0.3 / max(len(anomalies), 1),
                "timestamp": datetime.utcnow(),
                "anomaly": anomaly
            }
        
        yield self._progress_update(
            type="stage_completed",
            message=f"Detected {len(anomalies)} anomalies",
            progress=0.6,
            stage=ProcessingStage.ANOMALY_DETECTION
        )
        
        # Stage 4: Correlation (60-85%)
        yield self._progress_update(
            type="stage_started",
            message="Correlating anomalies across services",
            progress=0.6,
            stage=ProcessingStage.CORRELATION
        )
        
        correlations = await self.correlation_engine.correlate(anomalies)
        scored_correlations = self.confidence_scorer.score_all(correlations)
        
        for i, correlation in enumerate(scored_correlations):
            yield {
                "type": "correlation_found",
                "message": f"Found correlation: {correlation.description[:100]}",
                "progress": 0.6 + (i + 1) * 0.25 / max(len(scored_correlations), 1),
                "timestamp": datetime.utcnow(),
                "correlation": correlation
            }
        
        yield self._progress_update(
            type="stage_completed",
            message=f"Found {len(scored_correlations)} correlations",
            progress=0.85,
            stage=ProcessingStage.CORRELATION
        )
        
        # Stage 5: Finalize (85-100%)
        yield self._progress_update(
            type="stage_started",
            message="Finalizing diagnosis",
            progress=0.85,
            stage=ProcessingStage.CONFIDENCE_SCORING
        )
        
        # Build final response
        response = await self.run(request)
        
        yield {
            "type": "complete",
            "message": "Diagnosis completed successfully",
            "progress": 1.0,
            "timestamp": datetime.utcnow(),
            "diagnosis": response
        }
    
    async def _normalize_logs(self, request: DiagnosticRequest) -> List[NormalizedLog]:
        """Normalize logs from all sources"""
        logs_data = [
            {
                "service": log.source.service,
                "component": log.source.component,
                "node": log.source.node,
                "data": log.source.data
            }
            for log in request.logs
        ]
        
        return self.normalizer.batch_normalize(logs_data)
    
    def _build_summary(self, request: DiagnosticRequest, 
                      anomalies: List, 
                      correlations: List) -> DiagnosisSummary:
        """Build diagnosis summary"""
        # Find primary issue from highest confidence correlation
        if correlations:
            primary_correlation = max(correlations, key=lambda c: c.overall_confidence)
            primary_issue = primary_correlation.hypothesis
            confidence = primary_correlation.overall_confidence
        elif anomalies:
            primary_anomaly = max(anomalies, key=lambda a: a.confidence)
            primary_issue = primary_anomaly.description
            confidence = primary_anomaly.confidence
        else:
            primary_issue = "No significant issues detected"
            confidence = 1.0
        
        # Determine severity
        severities = [a.severity for a in anomalies]
        if Severity.CRITICAL in severities:
            severity = Severity.CRITICAL
        elif Severity.ERROR in severities:
            severity = Severity.ERROR
        elif Severity.WARNING in severities:
            severity = Severity.WARNING
        else:
            severity = Severity.INFO
        
        # Collect affected services and nodes
        affected_services = list(set(
            service
            for anomaly in anomalies
            for service in anomaly.services_affected
        ))
        
        affected_nodes = list(set(request.context.nodes)) if request.context.nodes else []
        
        # Estimate impact
        impact = self._estimate_impact(anomalies, correlations)
        
        return DiagnosisSummary(
            primary_issue=primary_issue,
            severity=severity,
            confidence=confidence,
            affected_services=affected_services,
            affected_nodes=affected_nodes,
            estimated_impact=impact
        )
    
    def _estimate_impact(self, anomalies: List, correlations: List) -> str:
        """Estimate business impact"""
        # Simple heuristic based on severity and count
        critical_count = sum(1 for a in anomalies if a.severity == Severity.CRITICAL)
        error_count = sum(1 for a in anomalies if a.severity == Severity.ERROR)
        
        if critical_count > 0:
            return f"Critical: {critical_count} critical issue(s) detected requiring immediate attention"
        elif error_count > 0:
            return f"High: {error_count} error(s) detected affecting service functionality"
        elif len(anomalies) > 0:
            return f"Medium: {len(anomalies)} warning(s) detected, monitoring recommended"
        else:
            return "Low: No significant issues detected"
    
    def _build_recommendations(self, anomalies: List, correlations: List) -> Recommendations:
        """Build recommendations based on diagnosis"""
        actions = []
        
        # Add actions based on anomaly types
        for anomaly in anomalies[:5]:  # Top 5 anomalies
            if anomaly.severity in [Severity.CRITICAL, Severity.ERROR]:
                actions.append(f"Investigate: {anomaly.description}")
        
        # Determine next agent
        if correlations:
            highest_confidence = max(correlations, key=lambda c: c.overall_confidence)
            if highest_confidence.overall_confidence >= settings.confidence_threshold_auto_remediate:
                next_agent = "remediation_agent"
                escalation_required = False
            elif highest_confidence.overall_confidence < settings.confidence_threshold_escalation:
                next_agent = "human_review"
                escalation_required = True
            else:
                next_agent = "root_cause_agent"
                escalation_required = False
        else:
            next_agent = "root_cause_agent"
            escalation_required = False
        
        return Recommendations(
            immediate_actions=actions,
            next_agent=next_agent,
            escalation_required=escalation_required,
            escalation_reason="Low confidence in automated diagnosis" if escalation_required else None
        )
    
    def _progress_update(self, type: str, message: str, 
                        progress: float, stage: ProcessingStage) -> Dict[str, Any]:
        """Create progress update"""
        return {
            "type": type,
            "message": message,
            "progress": progress,
            "timestamp": datetime.utcnow(),
            "stage": stage.value
        }
    
    def _estimate_tokens_used(self, context: str) -> int:
        """Estimate tokens used in request"""
        return len(context.split()) * 1.3
