"""Configuration management for Diagnostic Agent"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    app_name: str = "Diagnostic Agent"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    
    # LLM Configuration
    primary_model: str = "gemini-1.5-pro"
    fallback_model: str = "gpt-4o"
    
    # Gemini Configuration
    gemini_api_key: Optional[str] = Field(
        default=None,
        description="Google Gemini API key"
    )
    gemini_api_url: str = "https://generativelanguage.googleapis.com/v1beta"
    
    # GPT-4o Configuration (fallback)
    gpt4o_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API key"
    )
    gpt4o_api_url: str = "https://api.openai.com/v1"
    
    # Context Configuration
    max_context_tokens: int = 900_000  # Leave 100K for system prompt + output
    default_time_window_hours: int = 6
    max_time_window_hours: int = 24
    
    # Processing Configuration
    max_log_lines_per_source: int = 50_000
    max_anomalies_to_return: int = 20
    max_correlations_to_return: int = 10
    
    # Confidence Thresholds
    confidence_threshold_escalation: float = 0.7  # Below this, escalate to human
    confidence_threshold_auto_remediate: float = 0.85  # Above this, auto-remediate
    
    # Caching
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 3600  # 1 hour
    enable_caching: bool = True
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "json"  # json or text
    
    # Retry Configuration
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    retry_backoff_multiplier: float = 2.0
    
    # Timeout Configuration
    llm_timeout_seconds: int = 60
    request_timeout_seconds: int = 120
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get settings instance"""
    return settings
