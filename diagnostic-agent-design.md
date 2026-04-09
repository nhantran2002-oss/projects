# Diagnostic Agent - Detailed Design

## 📋 Overview

**Agent Name:** Diagnostic Agent  
**Primary Model:** Gemini 1.5 Pro  
**Fallback Model:** GPT-4o  
**Purpose:** Ingest, correlate, and analyze logs from multiple infrastructure services to identify anomalies and potential issues.

---

## 🎯 Objectives

1. **Ingest** logs from OpenStack, Ceph, and Contrail in near real-time
2. **Detect** anomalies using pattern recognition and statistical analysis
3. **Correlate** events across services and time
4. **Output** structured diagnosis with confidence scores
5. **Route** to appropriate downstream agents (Root Cause, Remediation)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                      Diagnostic Agent Architecture                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    Input Layer                                   │   │
│  ├─────────────────────────────────────────────────────────────────┤   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │   │
│  │  │  OpenStack   │  │     Ceph     │  │   Contrail   │          │   │
│  │  │    Logs      │  │     Logs     │  │    Logs      │          │   │
│  │  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │   │
│  │         │                 │                 │                   │   │
│  │         └─────────────────┴─────────────────┘                   │   │
│  │                            │                                    │   │
│  │                     Log Normalizer                              │   │
│  │                     (Timestamp, Format)                         │   │
│  └────────────────────────────┬────────────────────────────────────┘   │
│                               │                                        │
│  ┌────────────────────────────▼────────────────────────────────────┐   │
│  │                    Processing Layer                              │   │
│  ├─────────────────────────────────────────────────────────────────┤   │
│  │                                                                  │   │
│  │  ┌──────────────────────────────────────────────────────────┐   │   │
│  │  │              Context Builder (Gemini 1.5 Pro)            │   │   │
│  │  │  - Select relevant time window (default: 6h)            │   │   │
│  │  │  - Filter by severity/service                           │   │   │
│  │  │  - Sanitize sensitive data                              │   │   │
│  │  │  - Build prompt with context window optimization        │   │   │
│  │  └──────────────────────────┬───────────────────────────────┘   │   │
│  │                             │                                    │   │
│  │  ┌──────────────────────────▼───────────────────────────────┐   │   │
│  │  │              Anomaly Detector (Gemini 1.5 Pro)           │   │   │
│  │  │  - Statistical baseline comparison                      │   │   │
│  │  │  - Pattern matching (known issues)                      │   │   │
│  │  │  - Temporal anomaly detection                           │   │   │
│  │  │  - Multi-service correlation                            │   │   │
│  │  └──────────────────────────┬───────────────────────────────┘   │   │
│  │                             │                                    │   │
│  │  ┌──────────────────────────▼───────────────────────────────┐   │   │
│  │  │              Correlation Engine                          │   │   │
│  │  │  - Causal relationship identification                   │   │   │
│  │  │  - Event chain reconstruction                           │   │   │
│  │  │  - Root cause hypothesis generation                     │   │   │
│  │  └──────────────────────────┬───────────────────────────────┘   │   │
│  │                             │                                    │   │
│  │  ┌──────────────────────────▼───────────────────────────────┐   │   │
│  │  │              Confidence Scorer                           │   │   │
│  │  │  - Calculate confidence for each hypothesis             │   │   │
│  │  │  - Evidence weighting                                   │   │   │
│  │  │  - Uncertainty quantification                           │   │   │
│  │  └──────────────────────────┬───────────────────────────────┘   │   │
│  │                             │                                    │   │
│  └─────────────────────────────┼────────────────────────────────────┘   │
│                                │                                        │
│  ┌─────────────────────────────▼────────────────────────────────────┐   │
│  │                    Output Layer                                   │   │
│  ├─────────────────────────────────────────────────────────────────┤   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │   │
│  │  │  Diagnosis   │  │  Evidence    │  │  Next Steps  │          │   │
│  │  │  Report      │  │  Package     │  │  Router      │          │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘          │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 📥 Input Specification

### Supported Log Sources

| Source | Format | Endpoint | Frequency |
|--------|--------|----------|-----------|
| **OpenStack Nova** | JSON | `/var/log/nova/nova-api.log` | Real-time |
| **OpenStack Cinder** | JSON | `/var/log/cinder/cinder-volume.log` | Real-time |
| **OpenStack Neutron** | JSON | `/var/log/neutron/server.log` | Real-time |
| **Ceph MON** | Text | `/var/log/ceph/ceph-mon.log` | Real-time |
| **Ceph OSD** | Text | `/var/log/ceph/ceph-osd.log` | Real-time |
| **Ceph MGR** | JSON | `/var/log/ceph/ceph-mgr.log` | Real-time |
| **Contrail** | JSON | `/var/log/contrail/agent.log` | Real-time |
| **Prometheus** | JSON | Alertmanager webhooks | Event-driven |

### Input Schema

```json
{
  "incident_id": "uuid-v4",
  "timestamp": "2026-04-09T03:40:00Z",
  "trigger": {
    "type": "alert|manual|scheduled",
    "source": "prometheus|alertmanager|api",
    "severity": "critical|error|warning|info",
    "message": "Ceph OSD down on node-01"
  },
  "context": {
    "time_window": {
      "start": "2026-04-09T02:40:00Z",
      "end": "2026-04-09T04:40:00Z",
      "duration_hours": 2
    },
    "services": ["ceph", "openstack", "contrail"],
    "nodes": ["node-01", "node-02"],
    "components": {
      "ceph": ["osd", "mon", "mgr"],
      "openstack": ["nova", "cinder"],
      "contrail": ["agent", "controller"]
    }
  },
  "logs": {
    "sources": [
      {
        "service": "ceph",
        "component": "osd",
        "node": "node-01",
        "format": "text",
        "lines": 50000,
        "data": "..."
      }
    ],
    "metrics": [
      {
        "service": "ceph",
        "metric": "osd_op_latency",
        "data_points": 1000,
        "data": "..."
      }
    ]
  }
}
```

---

## 🧠 Processing Pipeline

### Stage 1: Log Normalization

```python
class LogNormalizer:
    """Normalize logs from different sources into unified format"""
    
    def normalize(self, raw_log: str, source: str) -> NormalizedLog:
        return NormalizedLog(
            timestamp=self.extract_timestamp(raw_log, source),
            level=self.extract_level(raw_log, source),
            service=self.extract_service(raw_log, source),
            component=self.extract_component(raw_log, source),
            node=self.extract_node(raw_log, source),
            message=self.sanitize(raw_log),  # Remove PII
            raw=raw_log
        )
    
    def sanitize(self, log: str) -> str:
        """Remove sensitive data before sending to external APIs"""
        patterns = [
            r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',  # IP addresses
            r'password\s*[=:]\s*\S+',  # Passwords
            r'api_key\s*[=:]\s*\S+',  # API keys
            r'token\s*[=:]\s*\S+',  # Tokens
        ]
        return re.sub(patterns, '[REDACTED]', log, flags=re.IGNORECASE)
```

### Stage 2: Context Builder

```python
class ContextBuilder:
    """Build optimized context for LLM analysis"""
    
    def build_context(self, logs: List[NormalizedLog], 
                     max_tokens: int = 900_000) -> str:
        """
        Build context within Gemini 1.5 Pro's 1M token limit
        Leave 100K tokens for system prompt and output
        """
        context_parts = [
            self.build_system_prompt(),
            self.build_incident_summary(logs),
            self.build_log_samples(logs, max_tokens),
            self.build_metrics_summary(logs),
            self.build_query()
        ]
        return "\n\n".join(context_parts)
    
    def build_system_prompt(self) -> str:
        return """
        You are an Infrastructure Diagnostic Agent specializing in 
        OpenStack, Ceph, and Juniper Contrail systems.
        
        Your task:
        1. Analyze the provided logs and metrics
        2. Identify anomalies and patterns
        3. Correlate events across services
        4. Generate hypotheses with confidence scores
        
        Output format: JSON with specific schema (see below)
        """
    
    def build_log_samples(self, logs: List[NormalizedLog], 
                         max_tokens: int) -> str:
        """
        Select most relevant logs within token budget
        Priority: ERROR > WARNING > INFO
        Recent logs weighted higher
        """
        # Sort by severity and recency
        sorted_logs = sorted(
            logs,
            key=lambda x: (self.severity_weight(x.level), x.timestamp),
            reverse=True
        )
        
        # Select top logs within budget
        selected = []
        current_tokens = 0
        for log in sorted_logs:
            token_count = len(log.message.split())  # Rough estimate
            if current_tokens + token_count < max_tokens:
                selected.append(log)
                current_tokens += token_count
            else:
                break
        
        return self.format_logs(selected)
```

### Stage 3: Anomaly Detection (Gemini 1.5 Pro)

```python
class AnomalyDetector:
    """Detect anomalies using LLM analysis"""
    
    SYSTEM_PROMPT = """
    Analyze the following infrastructure logs and identify anomalies.
    
    Focus on:
    1. Error patterns and sequences
    2. Unusual timing or frequency
    3. Cross-service correlations
    4. Known issue patterns
    
    Known patterns to detect:
    - Ceph OSD failures (network issues, disk failures, memory pressure)
    - OpenStack instance failures (nova-compute issues, network problems)
    - Contrail network issues (BGP flaps, route withdrawals)
    - Cascading failures (network → storage → compute)
    """
    
    async def detect(self, context: str) -> List[Anomaly]:
        response = await self.gemini_client.chat(
            system=self.SYSTEM_PROMPT,
            user=context,
            response_format={
                "type": "json_schema",
                "schema": self.anomaly_schema
            }
        )
        
        return self.parse_anomalies(response)
    
    anomaly_schema = {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "anomaly_id": {"type": "string"},
                "type": {
                    "type": "string",
                    "enum": ["error_pattern", "temporal", "correlation", "threshold"]
                },
                "description": {"type": "string"},
                "severity": {
                    "type": "string",
                    "enum": ["critical", "error", "warning", "info"]
                },
                "services_affected": {"type": "array", "items": {"type": "string"}},
                "time_range": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"}
                    }
                },
                "evidence": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "log_line": {"type": "string"},
                            "timestamp": {"type": "string"},
                            "relevance": {"type": "number"}
                        }
                    }
                },
                "confidence": {"type": "number", "minimum": 0, "maximum": 1}
            }
        }
    }
```

### Stage 4: Correlation Engine

```python
class CorrelationEngine:
    """Correlate anomalies across services and time"""
    
    async def correlate(self, anomalies: List[Anomaly]) -> List[Correlation]:
        """
        Find causal relationships between anomalies
        """
        prompt = f"""
        Given these detected anomalies, identify causal relationships:
        
        {json.dumps([a.to_dict() for a in anomalies], indent=2)}
        
        Consider:
        1. Temporal ordering (cause before effect)
        2. Service dependencies (network → storage → compute)
        3. Known failure patterns
        4. Event chains
        
        Output correlated events as chains.
        """
        
        response = await self.gemini_client.chat(
            system=self.SYSTEM_PROMPT,
            user=prompt,
            response_format=self.correlation_schema
        )
        
        return self.parse_correlations(response)
    
    correlation_schema = {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "chain_id": {"type": "string"},
                "description": {"type": "string"},
                "events": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "anomaly_id": {"type": "string"},
                            "role": {
                                "type": "string",
                                "enum": ["root_cause", "contributing", "effect", "symptom"]
                            },
                            "timestamp": {"type": "string"},
                            "confidence": {"type": "number"}
                        }
                    }
                },
                "overall_confidence": {"type": "number"},
                "hypothesis": {"type": "string"}
            }
        }
    }
```

### Stage 5: Confidence Scorer

```python
class ConfidenceScorer:
    """Calculate and validate confidence scores"""
    
    def score(self, correlation: Correlation) -> float:
        """
        Calculate final confidence score based on multiple factors
        """
        factors = {
            "evidence_count": self._score_evidence(correlation),
            "temporal_consistency": self._score_temporal(correlation),
            "pattern_match": self._score_pattern(correlation),
            "llm_confidence": self._score_llm(correlation)
        }
        
        # Weighted average
        weights = {
            "evidence_count": 0.25,
            "temporal_consistency": 0.25,
            "pattern_match": 0.25,
            "llm_confidence": 0.25
        }
        
        return sum(factors[k] * weights[k] for k in factors)
    
    def _score_evidence(self, correlation: Correlation) -> float:
        """More evidence = higher confidence"""
        evidence_count = len(correlation.events)
        return min(evidence_count / 10, 1.0)  # Cap at 10 pieces of evidence
    
    def _score_temporal(self, correlation: Correlation) -> float:
        """Check if temporal ordering makes sense"""
        events = sorted(correlation.events, key=lambda e: e.timestamp)
        for i in range(1, len(events)):
            if events[i].role == "root_cause" and i > 0:
                return 0.0  # Root cause should be first
        return 1.0
    
    def _score_pattern(self, correlation: Correlation) -> float:
        """Check against known patterns"""
        known_patterns = self.load_known_patterns()
        similarity = self.calculate_similarity(correlation, known_patterns)
        return similarity
    
    def _score_llm(self, correlation: Correlation) -> float:
        """Use LLM to validate confidence"""
        prompt = f"""
        Given this correlation analysis, rate the confidence (0-1):
        
        {json.dumps(correlation.to_dict())}
        
        Consider:
        - Quality of evidence
        - Completeness of data
        - Alternative explanations
        """
        
        response = await self.gemini_client.chat(
            user=prompt,
            response_format={"type": "number"}
        )
        return float(response)
```

---

## 📤 Output Specification

### Diagnosis Report Schema

```json
{
  "diagnosis_id": "uuid-v4",
  "timestamp": "2026-04-09T03:40:00Z",
  "incident_id": "uuid-v4",
  
  "summary": {
    "primary_issue": "Ceph OSD failure due to network interface issue",
    "severity": "critical",
    "confidence": 0.85,
    "affected_services": ["ceph", "openstack"],
    "affected_nodes": ["node-01", "node-02"],
    "estimated_impact": "12 volumes affected, 5 instances experiencing I/O errors"
  },
  
  "anomalies": [
    {
      "anomaly_id": "anom-001",
      "type": "error_pattern",
      "description": "Ceph OSD stopped responding",
      "severity": "critical",
      "services_affected": ["ceph"],
      "time_range": {
        "start": "2026-04-09T02:15:32Z",
        "end": "2026-04-09T02:20:00Z"
      },
      "evidence": [
        {
          "log_line": "osd.123 is down",
          "timestamp": "2026-04-09T02:15:32Z",
          "relevance": 0.95
        }
      ],
      "confidence": 0.92
    }
  ],
  
  "correlations": [
    {
      "chain_id": "chain-001",
      "description": "Network interface failure caused OSD down",
      "events": [
        {
          "anomaly_id": "anom-002",
          "role": "root_cause",
          "timestamp": "2026-04-09T02:15:30Z",
          "confidence": 0.88
        },
        {
          "anomaly_id": "anom-001",
          "role": "effect",
          "timestamp": "2026-04-09T02:15:32Z",
          "confidence": 0.92
        },
        {
          "anomaly_id": "anom-003",
          "role": "symptom",
          "timestamp": "2026-04-09T02:15:35Z",
          "confidence": 0.85
        }
      ],
      "overall_confidence": 0.88,
      "hypothesis": "NIC driver bug (Mellanox ConnectX-4, driver 5.4-1.0.1.1) caused intermittent network drops, leading to OSD timeout and subsequent I/O errors on instances"
    }
  ],
  
  "recommendations": {
    "immediate_actions": [
      "Verify network interface status on node-01",
      "Check dmesg for NIC errors",
      "Review ethtool statistics"
    ],
    "next_agent": "root_cause_agent",
    "escalation_required": false,
    "escalation_reason": null
  },
  
  "metadata": {
    "processing_time_ms": 5420,
    "tokens_used": 125000,
    "model_used": "gemini-1.5-pro",
    "version": "1.0"
  }
}
```

---

## 🔌 API Design

### REST API Endpoints

```python
# FastAPI implementation
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Diagnostic Agent API")

class DiagnosticRequest(BaseModel):
    incident_id: str
    trigger: dict
    context: dict
    logs: dict

class DiagnosticResponse(BaseModel):
    diagnosis_id: str
    summary: dict
    anomalies: list
    correlations: list
    recommendations: dict
    metadata: dict

@app.post("/diagnose", response_model=DiagnosticResponse)
async def diagnose(request: DiagnosticRequest):
    """
    Main diagnostic endpoint
    """
    try:
        agent = DiagnosticAgent()
        result = await agent.run(request)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "model": "gemini-1.5-pro",
        "uptime": "24h"
    }

@app.post("/diagnose/stream")
async def diagnose_stream(request: DiagnosticRequest):
    """
    Streaming diagnostic endpoint for real-time updates
    """
    async def generate():
        agent = DiagnosticAgent()
        async for update in agent.run_stream(request):
            yield f"data: {json.dumps(update)}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )
```

### gRPC API (for high-performance internal use)

```protobuf
syntax = "proto3";

package diagnostic;

service DiagnosticService {
  rpc Diagnose(DiagnosticRequest) returns (DiagnosisResponse);
  rpc DiagnoseStream(DiagnosticRequest) returns (stream DiagnosticUpdate);
  rpc Health(HealthCheckRequest) returns (HealthCheckResponse);
}

message DiagnosticRequest {
  string incident_id = 1;
  Trigger trigger = 2;
  Context context = 3;
  repeated LogSource logs = 4;
  repeated MetricSource metrics = 5;
}

message DiagnosticUpdate {
  enum UpdateType {
    UPDATE_TYPE_UNSPECIFIED = 0;
    LOG_INGESTION = 1;
    ANOMALY_DETECTED = 2;
    CORRELATION_FOUND = 3;
    DIAGNOSIS_COMPLETE = 4;
  }
  
  UpdateType type = 1;
  string message = 2;
  float progress = 3;
  optional Anomaly anomaly = 4;
  optional Correlation correlation = 5;
  optional Diagnosis diagnosis = 6;
}
```

---

## 🧪 Testing Strategy

### Unit Tests

```python
import pytest
from unittest.mock import AsyncMock, patch

class TestLogNormalizer:
    
    @pytest.mark.asyncio
    async def test_normalize_ceph_log(self):
        normalizer = LogNormalizer()
        raw_log = "2026-04-09 02:15:32.123 mon.node-01 [INFO] osd.123 is down"
        
        result = normalizer.normalize(raw_log, "ceph")
        
        assert result.timestamp == "2026-04-09T02:15:32.123Z"
        assert result.level == "INFO"
        assert result.service == "ceph"
        assert result.component == "mon"
        assert result.node == "node-01"
    
    @pytest.mark.asyncio
    async def test_sanitize_ip_addresses(self):
        normalizer = LogNormalizer()
        log = "Connection from 192.168.1.100 failed"
        
        result = normalizer.sanitize(log)
        
        assert "192.168.1.100" not in result
        assert "[REDACTED]" in result

class TestAnomalyDetector:
    
    @pytest.mark.asyncio
    async def test_detect_osd_failure(self):
        detector = AnomalyDetector()
        context = self.build_osd_failure_context()
        
        anomalies = await detector.detect(context)
        
        assert len(anomalies) > 0
        assert any(a.description == "Ceph OSD stopped responding" for a in anomalies)
        assert any(a.confidence > 0.8 for a in anomalies)
```

### Integration Tests

```python
class TestDiagnosticAgentIntegration:
    
    @pytest.mark.asyncio
    async def test_full_diagnostic_flow(self):
        """Test complete diagnostic flow with mock LLM"""
        agent = DiagnosticAgent()
        
        request = self.load_test_incident("ceph-osd-failure.json")
        
        with patch.object(agent, 'gemini_client') as mock_llm:
            mock_llm.chat = AsyncMock(return_value=self.mock_llm_response)
            
            result = await agent.run(request)
            
            assert result.summary.primary_issue is not None
            assert result.summary.confidence > 0.7
            assert len(result.anomalies) > 0
            assert len(result.correlations) > 0
    
    @pytest.mark.asyncio
    async def test_fallback_to_gpt4o(self):
        """Test fallback when Gemini is unavailable"""
        agent = DiagnosticAgent()
        
        with patch.object(agent, 'gemini_client') as mock_gemini:
            mock_gemini.chat = AsyncMock(side_effect=APIError("Service unavailable"))
            
            result = await agent.run(request)
            
            # Should fallback to GPT-4o
            assert result.metadata.model_used == "gpt-4o"
```

### Load Tests

```python
import locust

class DiagnosticAgentUser(HttpUser):
    """Load test for diagnostic agent"""
    
    def on_start(self):
        self.request = self.load_test_request()
    
    def test_diagnose(self):
        response = self.client.post(
            "/diagnose",
            json=self.request,
            timeout=30
        )
        assert response.status_code == 200
    
    def test_diagnose_stream(self):
        response = self.client.post(
            "/diagnose/stream",
            json=self.request,
            timeout=60
        )
        assert response.status_code == 200

# Run: locust -f load_test.py --host=http://localhost:8000
# Target: 100 requests/minute, <10s p95 latency
```

---

## 🚀 Deployment

### Docker Configuration

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV MODEL_PROVIDER=gemini
ENV MAX_CONTEXT_TOKENS=900000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: diagnostic-agent
  labels:
    app: diagnostic-agent
spec:
  replicas: 3
  selector:
    matchLabels:
      app: diagnostic-agent
  template:
    metadata:
      labels:
        app: diagnostic-agent
    spec:
      containers:
      - name: diagnostic-agent
        image: diagnostic-agent:1.0.0
        ports:
        - containerPort: 8000
        env:
        - name: GEMINI_API_KEY
          valueFrom:
            secretKeyRef:
              name: ai-models
              key: gemini-api-key
        - name: GPT4O_API_KEY
          valueFrom:
            secretKeyRef:
              name: ai-models
              key: gpt4o-api-key
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: diagnostic-agent
spec:
  selector:
    app: diagnostic-agent
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: ClusterIP
```

---

## 📊 Monitoring & Observability

### Metrics to Track

```python
from prometheus_client import Counter, Histogram, Gauge

# Request metrics
DIAGNOSIS_REQUESTS = Counter(
    'diagnosis_requests_total',
    'Total diagnosis requests',
    ['status', 'model_used']
)

DIAGNOSIS_DURATION = Histogram(
    'diagnosis_duration_seconds',
    'Time spent on diagnosis',
    ['model_used']
)

# Business metrics
ANOMALIES_DETECTED = Counter(
    'anomalies_detected_total',
    'Total anomalies detected',
    ['type', 'severity']
)

CONFIDENCE_SCORES = Histogram(
    'diagnosis_confidence_score',
    'Distribution of confidence scores'
)

# Resource metrics
TOKENS_USED = Counter(
    'tokens_used_total',
    'Total tokens used',
    ['model_used', 'type']  # type: input/output
)

API_COSTS = Counter(
    'api_costs_total',
    'Estimated API costs',
    ['model_used']
)
```

### Logging

```python
import structlog

logger = structlog.get_logger()

class DiagnosticAgent:
    
    async def run(self, request: DiagnosticRequest) -> DiagnosisResponse:
        logger.info(
            "diagnosis_started",
            incident_id=request.incident_id,
            services=request.context.services
        )
        
        try:
            # Stage 1: Log normalization
            logger.info("stage_started", stage="log_normalization")
            normalized_logs = await self.normalize_logs(request.logs)
            logger.info(
                "stage_completed",
                stage="log_normalization",
                logs_count=len(normalized_logs)
            )
            
            # Stage 2: Context building
            logger.info("stage_started", stage="context_building")
            context = self.build_context(normalized_logs)
            logger.info(
                "stage_completed",
                stage="context_building",
                tokens_used=len(context.split())
            )
            
            # Stage 3: Anomaly detection
            logger.info("stage_started", stage="anomaly_detection")
            anomalies = await self.detect_anomalies(context)
            logger.info(
                "stage_completed",
                stage="anomaly_detection",
                anomalies_detected=len(anomalies)
            )
            
            # ... more stages
            
            logger.info(
                "diagnosis_completed",
                incident_id=request.incident_id,
                confidence=result.summary.confidence,
                processing_time=processing_time
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "diagnosis_failed",
                incident_id=request.incident_id,
                error=str(e),
                exc_info=True
            )
            raise
```

---

## 🔒 Security Considerations

### Data Sanitization

```python
class DataSanitizer:
    """Ensure no sensitive data leaves the cluster"""
    
    SENSITIVE_PATTERNS = [
        # IP addresses (internal)
        (r'\b(10\.|172\.(1[6-9]|2[0-9]|3[01])|192\.168)\d{1,3}\.\d{1,3}\b', 'IP'),
        
        # Credentials
        (r'password\s*[=:]\s*\S+', 'PASSWORD'),
        (r'api_key\s*[=:]\s*\S+', 'API_KEY'),
        (r'token\s*[=:]\s*\S+', 'TOKEN'),
        (r'secret\s*[=:]\s*\S+', 'SECRET'),
        
        # Hostnames (optional, based on policy)
        (r'\b[a-z0-9]+\.internal\.[a-z]+\b', 'HOSTNAME'),
        
        # UUIDs (optional)
        (r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', 'UUID'),
    ]
    
    def sanitize(self, text: str) -> str:
        for pattern, label in self.SENSITIVE_PATTERNS:
            text = re.sub(pattern, f'[{label}]', text, flags=re.IGNORECASE)
        return text
    
    def audit(self, text: str) -> List[Match]:
        """Audit for sensitive data (for monitoring)"""
        matches = []
        for pattern, label in self.SENSITIVE_PATTERNS:
            matches.extend(re.finditer(pattern, text, flags=re.IGNORECASE))
        return matches
```

### API Key Management

```python
from google.cloud import secretmanager

class SecretManager:
    """Manage API keys securely"""
    
    def __init__(self):
        self.client = secretmanager.SecretManagerServiceClient()
    
    def get_api_key(self, provider: str) -> str:
        """Retrieve API key from secret manager"""
        secret_name = f"ai-models/{provider}-api-key"
        response = self.client.access_secret_version(
            request={"name": secret_name}
        )
        return response.payload.data.decode("UTF-8")
    
    def rotate_api_key(self, provider: str, new_key: str):
        """Rotate API key (admin only)"""
        # Implementation for key rotation
        pass
```

---

## 📈 Performance Optimization

### Caching Strategy

```python
from functools import lru_cache
import redis

class CacheManager:
    """Cache common diagnostic results"""
    
    def __init__(self):
        self.redis = redis.Redis(host='redis', port=6379, db=0)
    
    def get_cached_diagnosis(self, incident_signature: str) -> Optional[Diagnosis]:
        """Check cache before running full diagnosis"""
        cached = self.redis.get(f"diagnosis:{incident_signature}")
        if cached:
            return json.loads(cached)
        return None
    
    def cache_diagnosis(self, incident_signature: str, diagnosis: Diagnosis, ttl: int = 3600):
        """Cache diagnosis result"""
        self.redis.setex(
            f"diagnosis:{incident_signature}",
            ttl,
            json.dumps(diagnosis.to_dict())
        )
    
    def get_similar_incidents(self, current_incident: dict, top_k: int = 5):
        """Find similar past incidents for reference"""
        # Use vector similarity search
        pass
```

### Batch Processing

```python
class BatchProcessor:
    """Process multiple incidents in batch for efficiency"""
    
    async def process_batch(self, requests: List[DiagnosticRequest]) -> List[DiagnosisResponse]:
        """
        Process multiple requests efficiently
        - Combine log ingestion
        - Batch LLM calls when possible
        - Parallel processing where applicable
        """
        # Group by time window and services
        groups = self.group_requests(requests)
        
        results = []
        for group in groups:
            # Process group in parallel
            tasks = [self.process_group(group) for _ in range(num_workers)]
            group_results = await asyncio.gather(*tasks)
            results.extend(group_results)
        
        return results
```

---

## 🔄 Versioning & Updates

### Model Version Management

```python
class ModelVersionManager:
    """Manage model versions and rollbacks"""
    
    CURRENT_VERSIONS = {
        "diagnostic": "gemini-1.5-pro-001",
        "root_cause": "gpt-4o-2024-05-13",
        "remediation": "qwen-2.5-72b-v1"
    }
    
    def get_model(self, agent_type: str) -> str:
        """Get current model for agent type"""
        return self.CURRENT_VERSIONS.get(agent_type)
    
    def rollback(self, agent_type: str, version: str):
        """Rollback to previous version"""
        # Implementation for version rollback
        pass
```

---

## 📚 Next Steps

1. **Implement Stage 1** (Log Normalization + Context Builder)
2. **Set up test environment** with sample logs
3. **Integrate with Gemini 1.5 Pro** API
4. **Build evaluation framework** for confidence scoring
5. **Deploy to staging** and run load tests
6. **Iterate based on feedback**

---

*Document Version: 1.0*
*Created: 2026-04-09*
*Author: Trợ Lý 888 🦞*
