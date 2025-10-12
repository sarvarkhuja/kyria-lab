"""LLM Service - Direct interface to Ollama"""
from typing import AsyncGenerator, List, Dict
from app.services.ollama_service import ollama_service
from app.utils.logger import logger


class LLMService:
    """
    LLM Service using Ollama as the provider.
    Provides a consistent interface for chat completions.
    """
    
    def __init__(self):
        self.provider = ollama_service
        logger.info("Initialized LLM service with Ollama provider")
    
    async def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat completion responses from Ollama
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override
            
        Yields:
            str: Chunks of the response content
        """
        async for chunk in self.provider.stream_chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        ):
            yield chunk
    
    async def get_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
    ) -> str:
        """
        Get a complete chat response from Ollama
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override
            
        Returns:
            str: The complete response content
        """
        return await self.provider.get_chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )


# Global LLM service instance
llm_service = LLMService()

