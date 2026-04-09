# Diagnostic Agent

AI-powered infrastructure diagnostic agent for OpenStack, Ceph, and Juniper Contrail systems.

## 🚀 Features

- **Multi-source log analysis**: Ingest logs from OpenStack, Ceph, and Contrail
- **Anomaly detection**: Identify errors, patterns, and temporal anomalies
- **Cross-service correlation**: Link events across services and time
- **Confidence scoring**: Quantified confidence for each diagnosis
- **Hybrid model routing**: Gemini 1.5 Pro (primary) + GPT-4o (fallback)
- **Real-time streaming**: SSE-based progress updates
- **Security-first**: Data sanitization before external API calls
- **Observability**: Prometheus metrics + structured logging

## 📋 Requirements

- Python 3.11+
- Docker & Docker Compose (optional)
- Gemini 1.5 Pro API key
- GPT-4o API key (optional, for fallback)

## 🛠️ Installation

### Option 1: Docker Compose (Recommended)

```bash
# Clone repository
git clone <repository-url>
cd diagnostic-agent

# Copy environment file
cp .env.example .env

# Edit .env with your API keys
vim .env  # or your preferred editor

# Start services
docker-compose up -d

# Access API
curl http://localhost:8000/health
```

### Option 2: Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit .env with your API keys
vim .env

# Run application
uvicorn app.main:app --reload
```

## 📖 API Usage

### Health Check

```bash
curl http://localhost:8000/health
```

### Perform Diagnosis

```bash
curl -X POST http://localhost:8000/api/v1/diagnose \
  -H "Content-Type: application/json" \
  -d @diagnostic-request.json
```

**Example Request:**

```json
{
  "incident_id": "inc-12345",
  "trigger": {
    "type": "alert",
    "source": "prometheus",
    "severity": "critical",
    "message": "Ceph OSD down on node-01"
  },
  "context": {
    "time_window": {
      "start": "2026-04-09T02:00:00Z",
      "end": "2026-04-09T04:00:00Z",
      "duration_hours": 2
    },
    "services": ["ceph", "openstack"],
    "nodes": ["node-01", "node-02"],
    "components": {
      "ceph": ["osd", "mon"],
      "openstack": ["nova"]
    }
  },
  "logs": [
    {
      "service": "ceph",
      "component": "osd",
      "node": "node-01",
      "format": "text",
      "lines": 1000,
      "data": "2026-04-09 02:15:32.123 mon.node-01 [ERROR] osd.123 is down\n..."
    }
  ]
}
```

### Stream Diagnosis Progress

```bash
curl -X POST http://localhost:8000/api/v1/diagnose/stream \
  -H "Content-Type: application/json" \
  -d @diagnostic-request.json \
  --no-buffer
```

## 📊 Monitoring

### Prometheus Metrics

Access Prometheus at `http://localhost:9090`

Key metrics:
- `diagnosis_requests_total` - Total requests by status
- `diagnosis_duration_seconds` - Request latency
- `anomalies_detected_total` - Anomalies by type/severity
- `diagnosis_confidence_score` - Confidence distribution
- `tokens_used_total` - Token consumption

### Grafana Dashboard

Access Grafana at `http://localhost:3000`

Default credentials: `admin` / `admin`

## 🧪 Testing

```bash
# Run unit tests
pytest tests/unit -v

# Run integration tests
pytest tests/integration -v

# Run with coverage
pytest --cov=app --cov-report=html
```

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Log Sources   │───▶│  Normalization  │───▶│  Context Build  │
│ (OpenStack,     │    │   & Sanitization│    │     (Optimize)  │
│  Ceph, etc.)    │    └─────────────────┘    └────────┬────────┘
└─────────────────┘                                   │
                                                     ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Remediation   │◀───│   Correlation   │◀───│   Anomaly       │
│     Agent       │    │     Engine      │    │   Detection     │
│                 │    │                 │    │  (Gemini 1.5)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🔒 Security

- **Data Sanitization**: All logs are sanitized before sending to external APIs
- **API Key Management**: Use environment variables or secret manager
- **No PII**: IP addresses, credentials, and sensitive data are redacted
- **Audit Logging**: All sanitization actions are logged

## 📈 Performance

- **Latency**: < 10 seconds for typical diagnosis (p95)
- **Throughput**: 100+ requests/minute
- **Context Window**: Up to 1M tokens (Gemini 1.5 Pro)
- **Caching**: Redis-based cache for similar incidents

## 💰 Cost Estimation

Based on 100K incidents/month:

| Component | Cost/Month |
|-----------|------------|
| Gemini 1.5 Pro (log analysis) | ~$350 |
| GPT-4o (fallback, 5% usage) | ~$25 |
| Redis (caching) | ~$10 |
| **Total** | **~$385** |

With 30% cache hit rate: **~$270/month**

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License

## 📞 Support

For issues and questions:
- Open an issue on GitHub
- Contact the maintainers

---

*Built with ❤️ by Trợ Lý 888 🦞*
