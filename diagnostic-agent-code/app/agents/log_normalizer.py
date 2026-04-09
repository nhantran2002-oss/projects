"""Log normalization service"""

import re
from datetime import datetime
from typing import List, Optional
import structlog

from app.models import NormalizedLog

logger = structlog.get_logger(__name__)


class LogNormalizer:
    """Normalize logs from different sources into unified format"""
    
    # Timestamp patterns for different log formats
    TIMESTAMP_PATTERNS = {
        "ceph": [
            (r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+)", "%Y-%m-%d %H:%M:%S.%f"),
            (r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z?)", "%Y-%m-%dT%H:%M:%S.%f"),
        ],
        "openstack": [
            (r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+)\s+\+", "%Y-%m-%d %H:%M:%S.%f"),
            (r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z?)", "%Y-%m-%dT%H:%M:%S.%f"),
        ],
        "contrail": [
            (r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+)", "%Y-%m-%d %H:%M:%S.%f"),
        ],
        "default": [
            (r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[.\d]*Z?)", "%Y-%m-%dT%H:%M:%S.%f"),
            (r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[.\d]*)", "%Y-%m-%d %H:%M:%S.%f"),
        ],
    }
    
    # Level patterns
    LEVEL_PATTERNS = {
        "ERROR": r"\b(ERROR|CRITICAL|FATAL|ERR)\b",
        "WARNING": r"\b(WARNING|WARN|WARNINGS?)\b",
        "INFO": r"\b(INFO|NOTICE)\b",
        "DEBUG": r"\b(DEBUG|TRACE)\b",
    }
    
    # Component extraction patterns
    COMPONENT_PATTERNS = {
        "ceph": r"\b(mon|osd|mgr|mds|rgw|ceph)\.\w+",
        "openstack": r"\b(nova|cinder|neutron|keystone|glance|swift)\-\w+",
        "contrail": r"\b(agent|controller|analytics|config)\b",
    }
    
    # Sensitive data patterns
    SENSITIVE_PATTERNS = [
        (r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "[IP]"),
        (r"password\s*[=:]\s*\S+", "password=[PASSWORD]"),
        (r"api_key\s*[=:]\s*\S+", "api_key=[API_KEY]"),
        (r"token\s*[=:]\s*\S+", "token=[TOKEN]"),
        (r"secret\s*[=:]\s*\S+", "secret=[SECRET]"),
        (r'"?id"?\s*[=:]\s*"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"', 'id=[UUID]'),
    ]
    
    def __init__(self):
        self.logger = logger.bind(component="LogNormalizer")
    
    def normalize_logs(self, raw_logs: str, source: str) -> List[NormalizedLog]:
        """
        Normalize raw log data into structured format
        
        Args:
            raw_logs: Raw log text
            source: Log source type (ceph, openstack, contrail)
        
        Returns:
            List of normalized log entries
        """
        self.logger.info(
            "normalizing_logs",
            source=source,
            size_bytes=len(raw_logs)
        )
        
        lines = raw_logs.strip().split("\n")
        normalized = []
        
        for line in lines:
            if not line.strip():
                continue
            
            try:
                normalized_log = self.normalize(line, source)
                if normalized_log:
                    normalized.append(normalized_log)
            except Exception as e:
                self.logger.warning(
                    "failed_to_normalize_line",
                    error=str(e),
                    line=line[:100]
                )
        
        self.logger.info(
            "logs_normalized",
            source=source,
            total_lines=len(lines),
            normalized_count=len(normalized)
        )
        
        return normalized
    
    def normalize(self, raw_log: str, source: str) -> Optional[NormalizedLog]:
        """Normalize a single log line"""
        timestamp = self._extract_timestamp(raw_log, source)
        if not timestamp:
            return None
        
        level = self._extract_level(raw_log)
        service = self._extract_service(raw_log, source)
        component = self._extract_component(raw_log, source)
        node = self._extract_node(raw_log)
        message = self.sanitize(raw_log)
        
        return NormalizedLog(
            timestamp=timestamp,
            level=level,
            service=service,
            component=component,
            node=node,
            message=message,
            raw=raw_log,
            sanitized=True
        )
    
    def _extract_timestamp(self, log: str, source: str) -> Optional[datetime]:
        """Extract timestamp from log line"""
        patterns = self.TIMESTAMP_PATTERNS.get(source, self.TIMESTAMP_PATTERNS["default"])
        
        for pattern, fmt in patterns:
            match = re.search(pattern, log)
            if match:
                try:
                    timestamp_str = match.group(1)
                    # Handle 'Z' suffix (UTC)
                    if timestamp_str.endswith('Z'):
                        timestamp_str = timestamp_str[:-1] + '+00:00'
                    return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                except ValueError:
                    continue
        
        return None
    
    def _extract_level(self, log: str) -> str:
        """Extract log level"""
        log_upper = log.upper()
        
        for level, pattern in self.LEVEL_PATTERNS.items():
            if re.search(pattern, log_upper):
                return level
        
        return "INFO"  # Default level
    
    def _extract_service(self, log: str, source: str) -> str:
        """Extract service name"""
        return source
    
    def _extract_component(self, log: str, source: str) -> str:
        """Extract component name"""
        pattern = self.COMPONENT_PATTERNS.get(source)
        if pattern:
            match = re.search(pattern, log, re.IGNORECASE)
            if match:
                return match.group(0)
        
        return "unknown"
    
    def _extract_node(self, log: str) -> str:
        """Extract node/hostname from log"""
        # Common patterns for node names
        patterns = [
            r"\bmon\.(\w+)\b",  # Ceph MON pattern
            r"\bosd\.(\w+)\b",  # Ceph OSD pattern
            r"\bon\s+(\w+)\b",  # "on node-name" pattern
            r"\b(\w+-\d+)\s+\[",  # "node-name [" pattern
        ]
        
        for pattern in patterns:
            match = re.search(pattern, log)
            if match:
                return match.group(1)
        
        return "unknown"
    
    def sanitize(self, log: str) -> str:
        """
        Remove sensitive data from log
        
        This ensures no PII or credentials are sent to external APIs
        """
        sanitized = log
        
        for pattern, replacement in self.SENSITIVE_PATTERNS:
            sanitized = re.sub(pattern, replacement, sanitized, flags=re.IGNORECASE)
        
        return sanitized
    
    def batch_normalize(self, logs_data: List[dict]) -> List[NormalizedLog]:
        """
        Normalize multiple log sources in batch
        
        Args:
            logs_data: List of dicts with 'source', 'component', 'node', 'data'
        
        Returns:
            List of all normalized logs
        """
        all_normalized = []
        
        for log_data in logs_data:
            source = log_data.get("service", "unknown")
            data = log_data.get("data", "")
            
            normalized = self.normalize_logs(data, source)
            all_normalized.extend(normalized)
        
        # Sort by timestamp
        all_normalized.sort(key=lambda x: x.timestamp)
        
        self.logger.info(
            "batch_normalization_complete",
            total_logs=len(all_normalized),
            sources=len(logs_data)
        )
        
        return all_normalized
