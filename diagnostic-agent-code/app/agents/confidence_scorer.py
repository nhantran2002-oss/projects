"""Confidence scoring for correlations"""

from typing import List
import structlog

from app.models import Correlation

logger = structlog.get_logger(__name__)


class ConfidenceScorer:
    """Calculate and validate confidence scores"""
    
    def __init__(self):
        self.logger = logger.bind(component="ConfidenceScorer")
    
    def score_all(self, correlations: List[Correlation]) -> List[Correlation]:
        """
        Score all correlations
        
        Args:
            correlations: List of correlations to score
        
        Returns:
            Scored correlations (same objects, updated confidence)
        """
        for correlation in correlations:
            correlation.overall_confidence = self.score(correlation)
        
        # Sort by confidence (highest first)
        correlations.sort(key=lambda c: c.overall_confidence, reverse=True)
        
        return correlations
    
    def score(self, correlation: Correlation) -> float:
        """
        Calculate final confidence score
        
        Factors:
        - Evidence count and quality
        - Temporal consistency
        - Event chain completeness
        - Individual event confidence
        """
        factors = {
            "evidence_count": self._score_evidence(correlation),
            "temporal_consistency": self._score_temporal(correlation),
            "chain_completeness": self._score_completeness(correlation),
            "event_confidence": self._score_events(correlation),
        }
        
        # Weighted average
        weights = {
            "evidence_count": 0.20,
            "temporal_consistency": 0.30,
            "chain_completeness": 0.25,
            "event_confidence": 0.25,
        }
        
        score = sum(factors[k] * weights[k] for k in factors)
        
        self.logger.debug(
            "confidence_scored",
            chain_id=correlation.chain_id,
            score=score,
            factors=factors
        )
        
        return round(score, 3)
    
    def _score_evidence(self, correlation: Correlation) -> float:
        """
        Score based on evidence count
        
        More events in chain = more evidence = higher confidence
        """
        evidence_count = len(correlation.events)
        
        # Diminishing returns: 5+ events is plenty
        if evidence_count >= 5:
            return 1.0
        elif evidence_count >= 3:
            return 0.8
        elif evidence_count >= 2:
            return 0.6
        else:
            return 0.4
    
    def _score_temporal(self, correlation: Correlation) -> float:
        """
        Score based on temporal consistency
        
        Root cause should be first, symptoms last
        """
        if not correlation.events:
            return 0.0
        
        # Sort events by timestamp
        sorted_events = sorted(
            correlation.events,
            key=lambda e: e.timestamp or ""
        )
        
        # Check if root cause is first
        root_causes = [e for e in sorted_events if e.role.value == "root_cause"]
        if not root_causes:
            return 0.5  # No root cause identified
        
        first_event = sorted_events[0]
        
        # Root cause should be among first 2 events
        if first_event.role.value == "root_cause":
            return 1.0
        elif len(sorted_events) > 1 and sorted_events[1].role.value == "root_cause":
            return 0.8
        else:
            return 0.5
    
    def _score_completeness(self, correlation: Correlation) -> float:
        """
        Score based on chain completeness
        
        A complete chain has: root_cause → effect(s) → symptom(s)
        """
        roles = {e.role.value for e in correlation.events}
        
        has_root_cause = "root_cause" in roles
        has_effect = "effect" in roles or "contributing" in roles
        has_symptom = "symptom" in roles
        
        if has_root_cause and has_effect and has_symptom:
            return 1.0
        elif has_root_cause and has_effect:
            return 0.7
        elif has_root_cause:
            return 0.5
        else:
            return 0.3
    
    def _score_events(self, correlation: Correlation) -> float:
        """
        Score based on individual event confidence
        
        Average confidence of all events
        """
        if not correlation.events:
            return 0.0
        
        avg_confidence = sum(e.confidence for e in correlation.events) / len(correlation.events)
        return avg_confidence
    
    def validate_threshold(self, correlation: Correlation, 
                          threshold: float = 0.7) -> bool:
        """
        Check if correlation meets confidence threshold
        
        Args:
            correlation: Correlation to validate
            threshold: Minimum confidence threshold
        
        Returns:
            True if confidence >= threshold
        """
        return correlation.overall_confidence >= threshold
