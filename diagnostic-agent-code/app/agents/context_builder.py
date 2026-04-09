"""Context builder for LLM optimization"""

from typing import List, Dict
import structlog

from app.models import NormalizedLog, DiagnosticRequest
from app.config import settings

logger = structlog.get_logger(__name__)


class ContextBuilder:
    """Build optimized context for LLM analysis"""
    
    def __init__(self):
        self.logger = logger.bind(component="ContextBuilder")
        self.max_tokens = settings.max_context_tokens
    
    def build_context(self, request: DiagnosticRequest, 
                     normalized_logs: List[NormalizedLog]) -> str:
        """
        Build context within model's token limit
        
        Args:
            request: Diagnostic request with metadata
            normalized_logs: Pre-normalized log entries
        
        Returns:
            Optimized context string for LLM
        """
        self.logger.info(
            "building_context",
            incident_id=request.incident_id,
            logs_count=len(normalized_logs)
        )
        
        context_parts = [
            self._build_system_prompt(),
            self._build_incident_summary(request),
            self._build_log_analysis_context(normalized_logs),
            self._build_query(),
        ]
        
        context = "\n\n".join(context_parts)
        token_count = self._estimate_tokens(context)
        
        # Truncate if over limit
        if token_count > self.max_tokens:
            context = self._truncate_context(context, token_count)
        
        self.logger.info(
            "context_built",
            incident_id=request.incident_id,
            tokens_used=token_count,
            max_tokens=self.max_tokens
        )
        
        return context
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for the LLM"""
        return """
You are an Infrastructure Diagnostic Agent specializing in OpenStack, Ceph, and Juniper Contrail systems.

Your expertise includes:
- Ceph storage cluster diagnostics (OSD failures, MON issues, PG states)
- OpenStack compute/storage/network issues (Nova, Cinder, Neutron)
- Juniper Contrail SDN problems (BGP, routing, network policies)
- Cross-service failure correlation and root cause analysis

Your task:
1. Analyze the provided logs and metrics
2. Identify anomalies and error patterns
3. Correlate events across services and time
4. Generate hypotheses with confidence scores

Output format: JSON array of anomalies with the following schema:
{
  "anomalies": [
    {
      "anomaly_id": "string",
      "type": "error_pattern|temporal|correlation|threshold",
      "description": "string",
      "severity": "critical|error|warning|info",
      "services_affected": ["string"],
      "time_range": {"start": "ISO8601", "end": "ISO8601"},
      "evidence": [{"log_line": "string", "timestamp": "ISO8601", "relevance": 0.0-1.0}],
      "confidence": 0.0-1.0
    }
  ]
}

Focus on:
- Error patterns and sequences
- Unusual timing or frequency
- Cross-service correlations
- Known failure patterns (cascading failures, network → storage → compute)

Be specific and provide evidence for each anomaly.
"""
    
    def _build_incident_summary(self, request: DiagnosticRequest) -> str:
        """Build incident summary section"""
        return f"""
## INCIDENT SUMMARY

**Incident ID:** {request.incident_id}
**Trigger:** {request.trigger.type.value} from {request.trigger.source}
**Severity:** {request.trigger.severity.value}
**Message:** {request.trigger.message}

**Time Window:**
- Start: {request.context.time_window.start.isoformat()}
- End: {request.context.time_window.end.isoformat()}
- Duration: {request.context.time_window.duration_hours} hours

**Affected Services:** {', '.join(request.context.services) if request.context.services else 'All'}
**Affected Nodes:** {', '.join(request.context.nodes) if request.context.nodes else 'Unknown'}

**Components to Focus On:**
{self._format_components(request.context.components)}
"""
    
    def _format_components(self, components: Dict[str, List[str]]) -> str:
        """Format components section"""
        if not components:
            return "None specified"
        
        lines = []
        for service, comps in components.items():
            lines.append(f"- {service}: {', '.join(comps)}")
        return "\n".join(lines)
    
    def _build_log_analysis_context(self, logs: List[NormalizedLog]) -> str:
        """Build log analysis section with prioritized logs"""
        # Prioritize logs by severity and recency
        prioritized_logs = self._prioritize_logs(logs)
        
        # Select logs within token budget
        selected_logs = self._select_logs_within_budget(prioritized_logs)
        
        # Group by service for better readability
        grouped_logs = self._group_logs_by_service(selected_logs)
        
        return f"""
## LOG ANALYSIS

Total logs analyzed: {len(logs)}
Selected for detailed analysis: {len(selected_logs)}

{self._format_grouped_logs(grouped_logs)}
"""
    
    def _prioritize_logs(self, logs: List[NormalizedLog]) -> List[NormalizedLog]:
        """
        Prioritize logs by severity and recency
        
        Priority scores:
        - ERROR/CRITICAL: 100
        - WARNING: 50
        - INFO: 10
        - DEBUG: 1
        
        Recent logs get higher weight
        """
        severity_weights = {
            "ERROR": 100,
            "CRITICAL": 100,
            "FATAL": 100,
            "WARNING": 50,
            "WARN": 50,
            "INFO": 10,
            "DEBUG": 1,
        }
        
        def priority_score(log: NormalizedLog) -> float:
            severity_weight = severity_weights.get(log.level, 10)
            # Add recency bonus (simplified)
            return severity_weight
        
        return sorted(logs, key=priority_score, reverse=True)
    
    def _select_logs_within_budget(self, logs: List[NormalizedLog], 
                                   budget_ratio: float = 0.7) -> List[NormalizedLog]:
        """
        Select logs within token budget
        
        Args:
            logs: Prioritized log list
            budget_ratio: Percentage of max_tokens to use for logs
        
        Returns:
            Selected logs within budget
        """
        log_budget = int(self.max_tokens * budget_ratio)
        selected = []
        current_tokens = 0
        
        for log in logs:
            # Rough token estimate: 1 word ≈ 1.3 tokens
            token_count = len(log.message.split()) * 1.3
            
            if current_tokens + token_count < log_budget:
                selected.append(log)
                current_tokens += token_count
            else:
                break
        
        return selected
    
    def _group_logs_by_service(self, logs: List[NormalizedLog]) -> Dict[str, List[NormalizedLog]]:
        """Group logs by service"""
        grouped = {}
        for log in logs:
            if log.service not in grouped:
                grouped[log.service] = []
            grouped[log.service].append(log)
        return grouped
    
    def _format_grouped_logs(self, grouped: Dict[str, List[NormalizedLog]]) -> str:
        """Format grouped logs for LLM consumption"""
        sections = []
        
        for service, logs in grouped.items():
            section = f"### {service.upper()} Logs\n"
            section += f"Total entries: {len(logs)}\n\n"
            
            # Show top 20 logs per service
            for log in logs[:20]:
                section += f"[{log.timestamp.isoformat()}] [{log.level}] {log.component}: {log.message}\n"
            
            if len(logs) > 20:
                section += f"\n... and {len(logs) - 20} more entries\n"
            
            sections.append(section)
        
        return "\n\n".join(sections)
    
    def _build_query(self) -> str:
        """Build query section"""
        return """
## ANALYSIS REQUEST

Please analyze the above logs and:

1. Identify all anomalies (errors, warnings, unusual patterns)
2. For each anomaly:
   - Describe what happened
   - Assess severity
   - Provide evidence from logs
   - Estimate confidence (0.0-1.0)
3. Look for correlations between anomalies across services
4. Consider temporal relationships (what happened first?)

Return your analysis in the JSON format specified in the system prompt.
"""
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Rough token estimation
        
        Note: This is an approximation. Actual token count may vary.
        """
        # Simple estimation: 1 word ≈ 1.3 tokens
        words = len(text.split())
        return int(words * 1.3)
    
    def _truncate_context(self, context: str, current_tokens: int) -> str:
        """
        Truncate context to fit within token limit
        
        Strategy:
        1. Keep system prompt (required)
        2. Keep incident summary (required)
        3. Reduce log samples proportionally
        4. Keep query (required)
        """
        self.logger.warning(
            "truncating_context",
            current_tokens=current_tokens,
            max_tokens=self.max_tokens
        )
        
        # Split into sections
        parts = context.split("\n\n")
        system_prompt = parts[0]
        incident_summary = parts[1]
        logs_section = parts[2]
        query = parts[3]
        
        # Calculate how much to keep from logs
        overhead_tokens = (
            self._estimate_tokens(system_prompt) +
            self._estimate_tokens(incident_summary) +
            self._estimate_tokens(query)
        )
        
        available_for_logs = self.max_tokens - overhead_tokens - 1000  # Safety margin
        
        # Truncate logs section
        log_lines = logs_section.split("\n")
        truncated_logs = []
        current_log_tokens = 0
        
        for line in log_lines:
            line_tokens = self._estimate_tokens(line)
            if current_log_tokens + line_tokens < available_for_logs:
                truncated_logs.append(line)
                current_log_tokens += line_tokens
            else:
                truncated_logs.append(f"\n... [truncated to fit context window]")
                break
        
        # Rebuild context
        truncated_context = "\n\n".join([
            system_prompt,
            incident_summary,
            "\n".join(truncated_logs),
            query
        ])
        
        return truncated_context
