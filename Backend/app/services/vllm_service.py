"""vLLM service for streaming chat completions using OpenAI-compatible API"""
from typing import AsyncGenerator, List, Dict, Any
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings
from app.utils.logger import logger
import httpx


class VLLMService:
    """Service for interacting with vLLM via OpenAI-compatible API"""

    def __init__(self):
        self.client = AsyncOpenAI(
            base_url=settings.VLLM_BASE_URL,
            api_key="EMPTY",  # vLLM doesn't require API key
            timeout=settings.VLLM_TIMEOUT,
            max_retries=0,  # We handle retries manually
        )
        self.model = settings.VLLM_MODEL
        self.max_tokens = settings.VLLM_MAX_TOKENS
        self.temperature = settings.VLLM_TEMPERATURE
        self.top_p = settings.VLLM_TOP_P
        self.frequency_penalty = settings.VLLM_FREQUENCY_PENALTY
        self.presence_penalty = settings.VLLM_PRESENCE_PENALTY

    def _format_llama3_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Format messages for Llama-3 model.
        Llama-3-Instruct expects proper role formatting.
        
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
        Stream chat completion responses from vLLM
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override
            
        Yields:
            str: Chunks of the response content
        """
        try:
            logger.info(f"Starting vLLM streaming with model: {self.model}")
            logger.debug(f"vLLM base URL: {settings.VLLM_BASE_URL}")
            
            # Format messages for Llama-3
            formatted_messages = self._format_llama3_messages(messages)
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
            
            logger.info(f"vLLM streaming completed successfully ({chunk_count} chunks)")
            
        except httpx.ConnectError as e:
            logger.error(f"Failed to connect to vLLM server at {settings.VLLM_BASE_URL}: {e}")
            raise Exception(f"vLLM service unavailable. Please ensure the vLLM server is running.")
        
        except httpx.TimeoutException as e:
            logger.error(f"vLLM request timed out after {settings.VLLM_TIMEOUT}s: {e}")
            raise Exception(f"vLLM request timed out. The model may be overloaded.")
        
        except Exception as e:
            logger.error(f"Error in vLLM streaming: {type(e).__name__}: {e}")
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
        Get a complete chat response from vLLM (non-streaming)
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override
            
        Returns:
            str: The complete response content
        """
        try:
            logger.info(f"Making vLLM request with model: {self.model}")
            
            # Format messages for Llama-3
            formatted_messages = self._format_llama3_messages(messages)
            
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
            logger.info("vLLM request completed successfully")
            return content
            
        except httpx.ConnectError as e:
            logger.error(f"Failed to connect to vLLM server at {settings.VLLM_BASE_URL}: {e}")
            raise Exception(f"vLLM service unavailable. Please ensure the vLLM server is running.")
        
        except httpx.TimeoutException as e:
            logger.error(f"vLLM request timed out after {settings.VLLM_TIMEOUT}s: {e}")
            raise Exception(f"vLLM request timed out. The model may be overloaded.")
        
        except Exception as e:
            logger.error(f"Error in vLLM request: {type(e).__name__}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise

    async def health_check(self) -> bool:
        """
        Check if vLLM service is healthy and responding
        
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
            logger.error(f"vLLM health check failed: {e}")
            return False


# Global vLLM service instance
vllm_service = VLLMService()

