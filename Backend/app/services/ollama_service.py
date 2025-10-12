"""Ollama service for streaming chat completions using OpenAI-compatible API"""
from typing import AsyncGenerator, List, Dict, Any
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings
from app.utils.logger import logger
import httpx


class OllamaService:
    """Service for interacting with Ollama via OpenAI-compatible API"""

    def __init__(self):
        self.client = AsyncOpenAI(
            base_url=settings.OLLAMA_BASE_URL,
            api_key="ollama",  # Ollama doesn't require API key but OpenAI client needs something
            timeout=settings.OLLAMA_TIMEOUT,
            max_retries=0,  # We handle retries manually
        )
        self.model = settings.OLLAMA_MODEL
        self.max_tokens = settings.OLLAMA_MAX_TOKENS
        self.temperature = settings.OLLAMA_TEMPERATURE
        self.top_p = settings.OLLAMA_TOP_P
        self.frequency_penalty = settings.OLLAMA_FREQUENCY_PENALTY
        self.presence_penalty = settings.OLLAMA_PRESENCE_PENALTY

    def _format_llama_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Format messages for Llama model.
        Llama-3.1 expects proper role formatting.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            
        Returns:
            List[Dict[str, str]]: Formatted messages
        """
        formatted_messages = []
        
        # Add system message if not present
        if not messages or messages[0].get("role") != "system":
            formatted_messages.append({
                "role": "system",
                "content": "You are a helpful AI assistant. Provide clear, accurate, and concise responses."
            })
        
        # Add the rest of the messages
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            # Ensure role is valid (system, user, or assistant)
            if role not in ["system", "user", "assistant"]:
                role = "user"
            
            formatted_messages.append({
                "role": role,
                "content": content
            })
        
        return formatted_messages

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.ConnectError, httpx.TimeoutException)),
        reraise=True
    )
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
        try:
            logger.info(f"Starting Ollama streaming with model: {self.model}")
            logger.debug(f"Ollama base URL: {settings.OLLAMA_BASE_URL}")
            
            # Format messages for Llama
            formatted_messages = self._format_llama_messages(messages)
            logger.debug(f"Formatted messages: {formatted_messages}")
            
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=formatted_messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                top_p=self.top_p,
                frequency_penalty=self.frequency_penalty,
                presence_penalty=self.presence_penalty,
                stream=True,
            )
            
            chunk_count = 0
            async for chunk in stream:
                if chunk.choices and len(chunk.choices) > 0:
                    if chunk.choices[0].delta.content is not None:
                        content = chunk.choices[0].delta.content
                        chunk_count += 1
                        yield content
            
            logger.info(f"Ollama streaming completed successfully ({chunk_count} chunks)")
            
        except httpx.ConnectError as e:
            logger.error(f"Failed to connect to Ollama server at {settings.OLLAMA_BASE_URL}: {e}")
            raise Exception(f"Ollama service unavailable. Please ensure Ollama is running (ollama serve).")
        
        except httpx.TimeoutException as e:
            logger.error(f"Ollama request timed out after {settings.OLLAMA_TIMEOUT}s: {e}")
            raise Exception(f"Ollama request timed out. The model may be loading or overloaded.")
        
        except Exception as e:
            logger.error(f"Error in Ollama streaming: {type(e).__name__}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.ConnectError, httpx.TimeoutException)),
        reraise=True
    )
    async def get_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
    ) -> str:
        """
        Get a complete chat response from Ollama (non-streaming)
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override
            
        Returns:
            str: The complete response content
        """
        try:
            logger.info(f"Making Ollama request with model: {self.model}")
            
            # Format messages for Llama
            formatted_messages = self._format_llama_messages(messages)
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=formatted_messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                top_p=self.top_p,
                frequency_penalty=self.frequency_penalty,
                presence_penalty=self.presence_penalty,
                stream=False,
            )
            
            content = response.choices[0].message.content
            logger.info("Ollama request completed successfully")
            return content
            
        except httpx.ConnectError as e:
            logger.error(f"Failed to connect to Ollama server at {settings.OLLAMA_BASE_URL}: {e}")
            raise Exception(f"Ollama service unavailable. Please ensure Ollama is running (ollama serve).")
        
        except httpx.TimeoutException as e:
            logger.error(f"Ollama request timed out after {settings.OLLAMA_TIMEOUT}s: {e}")
            raise Exception(f"Ollama request timed out. The model may be loading or overloaded.")
        
        except Exception as e:
            logger.error(f"Error in Ollama request: {type(e).__name__}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise

    async def health_check(self) -> bool:
        """
        Check if Ollama service is healthy and responding
        
        Returns:
            bool: True if service is healthy, False otherwise
        """
        try:
            # Try to make a simple request
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hi"}],
                max_tokens=5,
                stream=False,
            )
            return True
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False


# Global Ollama service instance
ollama_service = OllamaService()

