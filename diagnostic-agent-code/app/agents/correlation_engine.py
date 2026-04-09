"""Correlation engine for event chains"""

import uuid
from typing import List
import structlog

from app.models import Correlation, CorrelationEvent, EventRole, Anomaly
from app.services.llm_service import LLMService

logger = structlog.get_logger(__name__)


class CorrelationEngine:
    """Correlate anomalies across services and time"""
    
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service
        self.logger = logger.bind(component="CorrelationEngine")
    
    async def correlate(self, anomalies: List[Anomaly]) -> List[Correlation]:
        """
        Find causal relationships between anomalies
        
        Args:
            anomalies: List of detected anomalies
        
        Returns:
            List of correlations (event chains)
        """
        self.logger.info(
            "correlation_started",
            anomalies_count=len(anomalies)
        )
        
        if not anomalies:
            return []
        
        # Build context for correlation
        context = self._build_correlation_context(anomalies)
        
        # Call LLM for correlation analysis
        try:
            response = await self.llm.chat(
                system=self.SYSTEM_PROMPT,
                user=context,
                temperature=0.3,
                response_format="json"
            )
            
            correlations = self._parse_correlations(response)
            
            self.logger.info(
                "correlation_completed",
                correlations_found=len(correlations)
            )
            
            return correlations
            
        except Exception as e:
            self.logger.error(
                "correlation_failed",
                error=str(e),
                exc_info=True
            )
            return []
    
    SYSTEM_PROMPT = """
You are an expert in infrastructure failure correlation.

Given a list of detected anomalies, your task is to:
1. Identify causal relationships between anomalies
2. Build event chains showing root cause → effects → symptoms
3. Assign roles to each event (root_cause, contributing, effect, symptom)
4. Generate hypotheses explaining the failure chain

Consider:
- Temporal ordering (cause must precede effect)
- Service dependencies (network → storage → compute)
- Known failure patterns
- Evidence strength

Output format: JSON array of correlations with schema:
{
  "correlations": [
    {
      "chain_id": "string",
      "description": "string",
      "events": [
        {
          "anomaly_id": "string",
          "role": "root_cause|contributing|effect|symptom",
          "timestamp": "ISO8601",
          "confidence": 0.0-1.0
        }
      ],
      "overall_confidence": 0.0-1.0,
      "hypothesis": "string"
    }
  ]
}
"""
    
    def _build_correlation_context(self, anomalies: List[Anomaly]) -> str:
        """Build context for correlation analysis"""
        anomaly_list = []
        
        for anomaly in anomalies:
            anomaly_list.append(f"""
Anomaly ID: {anomaly.anomaly_id}
Type: {anomaly.type.value}
Description: {anomaly.description}
Severity: {anomaly.severity.value}
Services: {', '.join(anomaly.services_affected)}
Time Range: {anomaly.time_range.get('start')} to {anomaly.time_range.get('end')}
Confidence: {anomaly.confidence}
Evidence:
{chr(10).join(f'  - {e["log_line"][:100]}' for e in anomaly.evidence[:5])}
""")
        
        return f"""
## DETECTED ANOMALIES

Total anomalies: {len(anomalies)}

{chr(10).join(anomaly_list)}

Please analyze these anomalies and identify causal relationships.
"""
    
    def _parse_correlations(self, response: str) -> List[Correlation]:
        """Parse LLM response into correlation objects"""
        import json
        
        try:
            data = json.loads(response)
            
            if isinstance(data, dict) and "correlations" in data:
                correlations_data = data["correlations"]
            elif isinstance(data, list):
                correlations_data = data
            else:
                return []
            
            correlations = []
            for item in correlations_data:
                try:
                    correlation = self._parse_correlation(item)
                    if correlation:
                        correlations.append(correlation)
                except Exception as e:
                    self.logger.warning(
                        "failed_to_parse_correlation",
                        error=str(e)
                    )
            
            return correlations
            
        except json.JSONDecodeError as e:
            self.logger.error(
                "failed_to_parse_json",
                error=str(e)
            )
            return []
    
    def _parse_correlation(self, data: dict) -> Correlation:
        """Parse single correlation"""
        events = []
        for event_data in data.get("events", []):
            role_str = event_data.get("role", "symptom").lower()
            role_map = {
                "root_cause": EventRole.ROOT_CAUSE,
                "contributing": EventRole.CONTRIBUTING,
                "effect": EventRole.EFFECT,
                "symptom": EventRole.SYMPTOM,
            }
            
            events.append(CorrelationEvent(
                anomaly_id=event_data.get("anomaly_id", ""),
                role=role_map.get(role_str, EventRole.SYMPTOM),
                timestamp=event_data.get("timestamp"),
                confidence=float(event_data.get("confidence", 0.0))
            ))
        
        return Correlation(
            chain_id=data.get("chain_id", str(uuid.uuid4())),
            description=data.get("description", ""),
            events=events,
            overall_confidence=float(data.get("overall_confidence", 0.0)),
            hypothesis=data.get("hypothesis", "")
        )
