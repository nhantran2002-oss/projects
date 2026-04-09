"""Prometheus metrics for monitoring"""

from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry


# Create custom registry
registry = CollectorRegistry()

# Request metrics
DIAGNOSIS_REQUESTS = Counter(
    'diagnosis_requests_total',
    'Total diagnosis requests',
    ['status', 'model_used'],
    registry=registry
)

DIAGNOSIS_DURATION = Histogram(
    'diagnosis_duration_seconds',
    'Time spent on diagnosis',
    ['model_used'],
    buckets=[0.5, 1, 2.5, 5, 10, 30, 60],
    registry=registry
)

# Business metrics
ANOMALIES_DETECTED = Counter(
    'anomalies_detected_total',
    'Total anomalies detected',
    ['type', 'severity'],
    registry=registry
)

CONFIDENCE_SCORES = Histogram(
    'diagnosis_confidence_score',
    'Distribution of confidence scores',
    buckets=[0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 1.0],
    registry=registry
)

# Resource metrics
TOKENS_USED = Counter(
    'tokens_used_total',
    'Total tokens used',
    ['model_used', 'type'],  # type: input/output/total
    registry=registry
)

API_COSTS = Counter(
    'api_costs_usd_total',
    'Estimated API costs in USD',
    ['model_used'],
    registry=registry
)

# Active requests gauge
ACTIVE_REQUESTS = Gauge(
    'active_diagnosis_requests',
    'Number of active diagnosis requests',
    registry=registry
)

# Cache metrics
CACHE_HITS = Counter(
    'cache_hits_total',
    'Total cache hits',
    registry=registry
)

CACHE_MISSES = Counter(
    'cache_misses_total',
    'Total cache misses',
    registry=registry
)


def get_registry():
    """Get the metrics registry"""
    return registry


def estimate_cost(tokens: int, model: str) -> float:
    """
    Estimate API cost based on tokens and model
    
    Pricing (approximate, per 1M tokens):
    - Gemini 1.5 Pro: $3.50 input, $10.50 output
    - GPT-4o: $5.00 input, $15.00 output
    """
    pricing = {
        "gemini-1.5-pro": {"input": 3.50, "output": 10.50},
        "gpt-4o": {"input": 5.00, "output": 15.00},
        "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    }
    
    model_price = pricing.get(model, {"input": 5.00, "output": 15.00})
    
    # Assume 80% input, 20% output
    input_tokens = int(tokens * 0.8)
    output_tokens = int(tokens * 0.2)
    
    cost = (
        (input_tokens / 1_000_000) * model_price["input"] +
        (output_tokens / 1_000_000) * model_price["output"]
    )
    
    return cost
