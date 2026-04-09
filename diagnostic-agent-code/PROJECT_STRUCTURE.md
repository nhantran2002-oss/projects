# Diagnostic Agent - Implementation

```
diagnostic-agent/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration management
│   ├── models.py               # Pydantic models
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── diagnostic_agent.py # Main agent orchestration
│   │   ├── log_normalizer.py   # Log normalization
│   │   ├── context_builder.py  # Context optimization
│   │   ├── anomaly_detector.py # Anomaly detection
│   │   ├── correlation_engine.py # Event correlation
│   │   └── confidence_scorer.py # Confidence calculation
│   ├── services/
│   │   ├── __init__.py
│   │   ├── llm_service.py      # LLM client abstraction
│   │   ├── gemini_client.py    # Gemini 1.5 Pro client
│   │   ├── gpt4o_client.py     # GPT-4o client (fallback)
│   │   └── cache_service.py    # Redis caching
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── sanitizer.py        # Data sanitization
│   │   ├── logger.py           # Structured logging
│   │   └── metrics.py          # Prometheus metrics
│   └── routers/
│       ├── __init__.py
│       └── diagnose.py         # API endpoints
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── test_normalizer.py
│   │   ├── test_context_builder.py
│   │   └── test_scorer.py
│   └── integration/
│       └── test_diagnostic_agent.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```
