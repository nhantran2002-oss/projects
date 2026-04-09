"""LLM service abstraction"""

from abc import ABC, abstractmethod
from typing import Optional
import structlog

from app.config import settings

logger = structlog.get_logger(__name__)


class LLMService(ABC):
    """Abstract base class for LLM services"""
    
    @abstractmethod
    async def chat(self, system: str, user: str, **kwargs) -> str:
        """Send chat request to LLM"""
        pass
    
    @abstractmethod
    def get_model_name(self) -> str:
        """Get model name"""
        pass
    
    def with_fallback(self):
        """Return self with fallback capability"""
        return self


class FallbackLLMService:
    """LLM service with fallback capability"""
    
    def __init__(self, primary: LLMService, fallback: LLMService):
        self.primary = primary
        self.fallback = fallback
        self.logger = logger.bind(component="FallbackLLMService")
    
    async def chat(self, system: str, user: str, **kwargs) -> str:
        """Try primary, fallback if fails"""
        try:
            self.logger.info("using_primary_model", model=self.primary.get_model_name())
            return await self.primary.chat(system, user, **kwargs)
        except Exception as e:
            self.logger.warning(
                "primary_model_failed",
                error=str(e),
                "falling_back_to",
                model=self.fallback.get_model_name()
            )
            return await self.fallback.chat(system, user, **kwargs)
    
    def get_model_name(self) -> str:
        return f"{self.primary.get_model_name()} (with {self.fallback.get_model_name()} fallback)"
