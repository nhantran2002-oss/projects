"""Gemini 1.5 Pro client implementation"""

import google.generativeai as genai
from typing import Optional, Dict, Any
import structlog

from app.services.llm_service import LLMService
from app.config import settings

logger = structlog.get_logger(__name__)


class GeminiClient(LLMService):
    """Gemini 1.5 Pro API client"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.gemini_api_key
        self.model_name = settings.primary_model
        
        if not self.api_key:
            raise ValueError("Gemini API key not configured")
        
        # Configure gemini client
        genai.configure(api_key=self.api_key)
        
        self.model = genai.GenerativeModel(self.model_name)
        self.logger = logger.bind(component="GeminiClient", model=self.model_name)
    
    async def chat(self, system: str, user: str, 
                   temperature: float = 0.3,
                   response_format: Optional[str] = None,
                   **kwargs) -> str:
        """
        Send chat request to Gemini
        
        Args:
            system: System prompt
            user: User message
            temperature: Sampling temperature (0.0-1.0)
            response_format: Expected response format ("json", "text")
            **kwargs: Additional generation config
        
        Returns:
            Model response as string
        """
        self.logger.debug(
            "chat_request",
            system_length=len(system),
            user_length=len(user),
            temperature=temperature
        )
        
        try:
            # Build generation config
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": 8192,
            }
            
            # Add response format if specified
            if response_format == "json":
                generation_config["response_mime_type"] = "application/json"
            
            # Combine system and user prompts
            # Gemini uses system_instruction for system prompt
            full_prompt = f"""{system}

---

{user}"""
            
            # Generate response
            response = self.model.generate_content(
                full_prompt,
                generation_config=generation_config,
                **kwargs
            )
            
            # Extract text from response
            result = response.text
            
            self.logger.info(
                "chat_response",
                response_length=len(result)
            )
            
            return result
            
        except Exception as e:
            self.logger.error(
                "chat_failed",
                error=str(e),
                exc_info=True
            )
            raise
    
    def get_model_name(self) -> str:
        return self.model_name
    
    def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text
        
        Note: This is an approximation
        """
        # Rough estimate: 1 word ≈ 1.3 tokens
        return len(text.split()) * 1.3
