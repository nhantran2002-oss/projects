"""Data sanitization utilities"""

import re
from typing import List, Tuple
import structlog

logger = structlog.get_logger(__name__)


class DataSanitizer:
    """Sanitize sensitive data from logs and requests"""
    
    # Patterns to redact
    SENSITIVE_PATTERNS: List[Tuple[str, str]] = [
        # IP addresses (private ranges)
        (r'\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[IP]'),
        (r'\b172\.(1[6-9]|2[0-9]|3[01])\.\d{1,3}\.\d{1,3}\b', '[IP]'),
        (r'\b192\.168\.\d{1,3}\.\d{1,3}\b', '[IP]'),
        
        # Credentials
        (r'password\s*[=:]\s*["\']?[\w@#$%^&*]+["\']?', 'password=[REDACTED]'),
        (r'passwd\s*[=:]\s*["\']?[\w@#$%^&*]+["\']?', 'passwd=[REDACTED]'),
        (r'api_key\s*[=:]\s*["\']?[\w-]+["\']?', 'api_key=[REDACTED]'),
        (r'apikey\s*[=:]\s*["\']?[\w-]+["\']?', 'apikey=[REDACTED]'),
        (r'token\s*[=:]\s*["\']?[\w-]+["\']?', 'token=[REDACTED]'),
        (r'secret\s*[=:]\s*["\']?[\w-]+["\']?', 'secret=[REDACTED]'),
        
        # UUIDs (optional, based on policy)
        (r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', '[UUID]'),
        
        # Email addresses
        (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]'),
        
        # AWS/Azure/GCP specific patterns
        (r'AKIA[0-9A-Z]{16}', '[AWS_KEY]'),
        (r'eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*', '[JWT]'),
    ]
    
    def __init__(self):
        self.logger = logger.bind(component="DataSanitizer")
    
    def sanitize(self, text: str) -> str:
        """
        Sanitize text by removing sensitive data
        
        Args:
            text: Text to sanitize
        
        Returns:
            Sanitized text with sensitive data redacted
        """
        sanitized = text
        
        for pattern, replacement in self.SENSITIVE_PATTERNS:
            sanitized = re.sub(pattern, replacement, sanitized, flags=re.IGNORECASE)
        
        return sanitized
    
    def sanitize_batch(self, texts: List[str]) -> List[str]:
        """Sanitize multiple texts"""
        return [self.sanitize(text) for text in texts]
    
    def audit(self, text: str) -> List[dict]:
        """
        Audit text for sensitive data (before sanitization)
        
        Returns list of found sensitive data with positions
        """
        findings = []
        
        for pattern, label in self.SENSITIVE_PATTERNS:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                findings.append({
                    "type": label,
                    "start": match.start(),
                    "end": match.end(),
                    "matched": match.group()[:50] + "..." if len(match.group()) > 50 else match.group()
                })
        
        if findings:
            self.logger.warning(
                "sensitive_data_found",
                count=len(findings),
                types=list(set(f["type"] for f in findings))
            )
        
        return findings
    
    def is_safe(self, text: str) -> bool:
        """Check if text is safe to send to external APIs"""
        return len(self.audit(text)) == 0
