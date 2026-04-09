"""Anomaly detection using LLM"""

import json
import uuid
from typing import List, Optional
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from app.models import Anomaly, AnomalyType, Severity
from app.services.llm_service import LLMService

logger = structlog.get_logger(__name__)


class AnomalyDetector:
    """Detect anomalies using LLM analysis"""
    
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service
        self.logger = logger.bind(component="AnomalyDetector")
    
    async def detect(self, context: str) -> List[Anomaly]:
        """
        Detect anomalies in the provided context
        
        Args:
            context: Built context with logs and metadata
        
        Returns:
            List of detected anomalies
        """
        self.logger.info("anomaly_detection_started")
        
        try:
            response = await self._call_llm(context)
            anomalies = self._parse_response(response)
            
            self.logger.info(
                "anomaly_detection_completed",
                anomalies_detected=len(anomalies)
            )
            
            return anomalies
            
        except Exception as e:
            self.logger.error(
                "anomaly_detection_failed",
                error=str(e),
                exc_info=True
            )
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def _call_llm(self, context: str) -> str:
        """Call LLM with retry logic"""
        system_prompt = self._extract_system_prompt(context)
        
        response = await self.llm.chat(
            system=system_prompt,
            user=context,
            temperature=0.3,  # Low temperature for consistency
            response_format="json"
        )
        
        return response
    
    def _extract_system_prompt(self, context: str) -> str:
        """Extract system prompt from context"""
        # System prompt is the first section
        parts = context.split("\n\n")
        return parts[0] if parts else ""
    
    def _parse_response(self, response: str) -> List[Anomaly]:
        """Parse LLM response into anomaly objects"""
        try:
            # Try to parse as JSON
            data = json.loads(response)
            
            # Handle different response formats
            if isinstance(data, dict) and "anomalies" in data:
                anomalies_data = data["anomalies"]
            elif isinstance(data, list):
                anomalies_data = data
            else:
                self.logger.warning("unexpected_response_format", data=str(data)[:200])
                return []
            
            anomalies = []
            for item in anomalies_data:
                try:
                    anomaly = self._parse_anomaly(item)
                    if anomaly:
                        anomalies.append(anomaly)
                except Exception as e:
                    self.logger.warning(
                        "failed_to_parse_anomaly",
                        error=str(e),
                        item=str(item)[:100]
                    )
            
            return anomalies
            
        except json.JSONDecodeError as e:
            self.logger.error(
                "failed_to_parse_json_response",
                error=str(e),
                response=response[:500]
            )
            return []
    
    def _parse_anomaly(self, data: dict) -> Optional[Anomaly]:
        """Parse single anomaly from dict"""
        try:
            # Parse time range
            time_range = data.get("time_range", {})
            time_range_parsed = {
                "start": time_range.get("start"),
                "end": time_range.get("end"),
            }
            
            # Parse evidence
            evidence = []
            for item in data.get("evidence", []):
                evidence.append({
                    "log_line": item.get("log_line", ""),
                    "timestamp": item.get("timestamp"),
                    "relevance": float(item.get("relevance", 0.0)),
                })
            
            # Determine severity
            severity_str = data.get("severity", "info").lower()
            severity_map = {
                "critical": Severity.CRITICAL,
                "error": Severity.ERROR,
                "warning": Severity.WARNING,
                "info": Severity.INFO,
            }
            severity = severity_map.get(severity_str, Severity.INFO)
            
            # Determine type
            type_str = data.get("type", "error_pattern").lower()
            type_map = {
                "error_pattern": AnomalyType.ERROR_PATTERN,
                "temporal": AnomalyType.TEMPORAL,
                "correlation": AnomalyType.CORRELATION,
                "threshold": AnomalyType.THRESHOLD,
            }
            anomaly_type = type_map.get(type_str, AnomalyType.ERROR_PATTERN)
            
            return Anomaly(
                anomaly_id=data.get("anomaly_id", str(uuid.uuid4())),
                type=anomaly_type,
                description=data.get("description", ""),
                severity=severity,
                services_affected=data.get("services_affected", []),
                time_range=time_range_parsed,
                evidence=evidence,
                confidence=float(data.get("confidence", 0.0)),
            )
            
        except Exception as e:
            self.logger.warning(
                "failed_to_parse_anomaly_item",
                error=str(e),
                data=str(data)[:200]
            )
            return None
    
    def detect_with_fallback(self, context: str) -> List[Anomaly]:
        """
        Detect anomalies with fallback to alternative model
        
        Args:
            context: Built context
        
        Returns:
            List of anomalies
        """
        try:
            return self.detect(context)
        except Exception as e:
            self.logger.warning(
                "primary_detection_failed",
                error=str(e),
                "falling_back_to_alternative_model"
            )
            
            # Try fallback model
            return self.llm.with_fallback().detect(context)
    
    def get_known_patterns(self) -> List[dict]:
        """
        Get known failure patterns for reference
        
        These can be used to enhance detection accuracy
        """
        return [
            {
                "pattern_id": "ceph-osd-down",
                "name": "Ceph OSD Down",
                "indicators": [
                    "osd.*is down",
                    "osd.*timed out",
                    "health check failed",
                ],
                "typical_causes": [
                    "Network interface failure",
                    "Disk failure",
                    "Memory pressure",
                    "OS unresponsiveness",
                ],
            },
            {
                "pattern_id": "nova-instance-error",
                "name": "Nova Instance Error",
                "indicators": [
                    "instance.*error",
                    "spawn.*failed",
                    "libvirt.*error",
                ],
                "typical_causes": [
                    "Compute node resource exhaustion",
                    "Network configuration issue",
                    "Storage connectivity problem",
                    "Hypervisor failure",
                ],
            },
            {
                "pattern_id": "contrail-network-flap",
                "name": "Contrail Network Flapping",
                "indicators": [
                    "bgp.*peer.*down",
                    "route.*withdrawn",
                    "connection.*reset",
                ],
                "typical_causes": [
                    "Network device failure",
                    "Configuration change",
                    "Resource exhaustion",
                    "Software bug",
                ],
            },
        ]
