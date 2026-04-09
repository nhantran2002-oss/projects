"""API router for diagnostic endpoints"""

import uuid
import time
from typing import AsyncGenerator
from fastapi import APIRouter, HTTPException, Request
from sse_starlette.sse import EventSourceResponse

from app.models import (
    DiagnosticRequest, 
    DiagnosisResponse, 
    DiagnosticUpdate,
    Anomaly,
    Correlation
)
from app.agents.diagnostic_agent import DiagnosticAgent
from app.utils.metrics import (
    DIAGNOSIS_REQUESTS,
    DIAGNOSIS_DURATION,
    ANOMALIES_DETECTED,
    TOKENS_USED
)

router = APIRouter()


@router.post("/diagnose", response_model=DiagnosisResponse)
async def diagnose(request: DiagnosticRequest) -> DiagnosisResponse:
    """
    Perform diagnostic analysis on infrastructure logs
    
    - Analyzes logs from OpenStack, Ceph, and Contrail
    - Detects anomalies and patterns
    - Correlates events across services
    - Returns structured diagnosis with confidence scores
    """
    start_time = time.time()
    
    try:
        agent = DiagnosticAgent()
        result = await agent.run(request)
        
        # Record metrics
        duration = time.time() - start_time
        DIAGNOSIS_REQUESTS.labels(status="success", model_used=result.metadata.model_used).inc()
        DIAGNOSIS_DURATION.labels(model_used=result.metadata.model_used).observe(duration)
        
        for anomaly in result.anomalies:
            ANOMALIES_DETECTED.labels(
                type=anomaly.type.value,
                severity=anomaly.severity.value
            ).inc()
        
        TOKENS_USED.labels(model_used=result.metadata.model_used, type="total").inc(result.metadata.tokens_used)
        
        return result
        
    except ValueError as e:
        DIAGNOSIS_REQUESTS.labels(status="validation_error", model_used="unknown").inc()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        DIAGNOSIS_REQUESTS.labels(status="error", model_used="unknown").inc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/diagnose/stream")
async def diagnose_stream(request: DiagnosticRequest) -> EventSourceResponse:
    """
    Stream diagnostic analysis progress in real-time
    
    Returns Server-Sent Events (SSE) with:
    - Progress updates
    - Anomalies as they're detected
    - Correlations as they're found
    - Final diagnosis
    """
    async def generate() -> AsyncGenerator[DiagnosticUpdate, None]:
        start_time = time.time()
        
        try:
            agent = DiagnosticAgent()
            
            # Stream updates from agent
            async for update in agent.run_stream(request):
                yield DiagnosticUpdate(
                    update_type=update["type"],
                    message=update["message"],
                    progress=update["progress"],
                    timestamp=update["timestamp"],
                    anomaly=update.get("anomaly"),
                    correlation=update.get("correlation"),
                    diagnosis=update.get("diagnosis")
                )
            
            # Record metrics on completion
            duration = time.time() - start_time
            DIAGNOSIS_REQUESTS.labels(status="success_stream", model_used="gemini-1.5-pro").inc()
            DIAGNOSIS_DURATION.labels(model_used="gemini-1.5-pro").observe(duration)
            
        except Exception as e:
            DIAGNOSIS_REQUESTS.labels(status="error_stream", model_used="unknown").inc()
            yield DiagnosticUpdate(
                update_type="error",
                message=f"Diagnosis failed: {str(e)}",
                progress=1.0,
                timestamp=update["timestamp"] if "update" in locals() else None
            )
    
    return EventSourceResponse(generate())


@router.get("/models")
async def list_models():
    """List available LLM models"""
    from app.config import settings
    
    return {
        "primary": settings.primary_model,
        "fallback": settings.fallback_model,
        "available": [settings.primary_model, settings.fallback_model]
    }


@router.post("/health/check-deep")
async def deep_health_check():
    """
    Deep health check - verifies LLM connectivity
    
    Returns detailed health status including model availability
    """
    from app.services.gemini_client import GeminiClient
    from app.config import settings
    
    health_status = {
        "status": "healthy",
        "components": {}
    }
    
    # Check Gemini
    try:
        gemini = GeminiClient()
        test_response = await gemini.chat(
            system="You are a helpful assistant.",
            user="Say 'ok' if you're working."
        )
        health_status["components"]["gemini"] = {
            "status": "healthy" if "ok" in test_response.lower() else "degraded",
            "model": gemini.get_model_name()
        }
    except Exception as e:
        health_status["components"]["gemini"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    return health_status
