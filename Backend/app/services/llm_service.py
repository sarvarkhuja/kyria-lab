"""LLM Service Factory - Abstract interface for switching between LLM providers"""
from typing import AsyncGenerator, List, Dict, Protocol
from app.core.config import settings
from app.utils.logger import logger


class LLMProvider(Protocol):
    """Protocol defining the interface for LLM providers"""
    
    async def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
    ) -> AsyncGenerator[str, None]:
        """Stream chat completion responses"""
        ...
    
    async def get_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
    ) -> str:
        """Get a complete chat response (non-streaming)"""
        ...


class LLMService:
    """
    Factory class for LLM providers.
    Allows runtime switching between OpenAI, vLLM, and other providers.
    """
    
    def __init__(self):
        self.provider: LLMProvider = self._initialize_provider()
        logger.info(f"Initialized LLM service with provider: {settings.LLM_PROVIDER}")
    
    def _initialize_provider(self) -> LLMProvider:
        """
        Initialize the appropriate LLM provider based on configuration
        
        Returns:
            LLMProvider: The initialized provider instance
        """
        provider_name = settings.LLM_PROVIDER.lower()
        
        if provider_name == "openai":
            from app.services.openai_service import openai_service
            logger.info("Using OpenAI as LLM provider")
            return openai_service
        
        elif provider_name == "vllm":
            from app.services.vllm_service import vllm_service
            logger.info("Using vLLM as LLM provider")
            return vllm_service
        
        elif provider_name == "ollama":
            from app.services.ollama_service import ollama_service
            logger.info("Using Ollama as LLM provider")
            return ollama_service
        
        else:
            logger.warning(
                f"Unknown LLM provider '{provider_name}', falling back to Ollama. "
                f"Valid options: 'openai', 'vllm', 'ollama'"
            )
            from app.services.ollama_service import ollama_service
            return ollama_service
    
    async def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat completion responses from the configured provider
        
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
        Get a complete chat response from the configured provider
        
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
    
    def switch_provider(self, provider_name: str):
        """
        Dynamically switch to a different LLM provider
        
        Args:
            provider_name: Name of the provider to switch to ('openai' or 'vllm')
        """
        old_provider = settings.LLM_PROVIDER
        settings.LLM_PROVIDER = provider_name
        self.provider = self._initialize_provider()
        logger.info(f"Switched LLM provider from {old_provider} to {provider_name}")
    
    def get_current_provider(self) -> str:
        """
        Get the name of the currently active provider
        
        Returns:
            str: Provider name
        """
        return settings.LLM_PROVIDER


# Global LLM service instance
llm_service = LLMService()

