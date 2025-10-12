"""OpenAI service for streaming chat completions"""
from typing import AsyncGenerator, List, Dict, Any
from openai import AsyncOpenAI
from app.core.config import settings
from app.utils.logger import logger


class OpenAIService:
    """Service for interacting with OpenAI API"""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        self.temperature = settings.OPENAI_TEMPERATURE

    async def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat completion responses from OpenAI

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override

        Yields:
            str: Chunks of the response content
        """
        try:
            logger.info(f"Starting OpenAI streaming with model: {self.model}")

            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                stream=True,
            )

            async for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    content = chunk.choices[0].delta.content
                    yield content

            logger.info("OpenAI streaming completed successfully")

        except Exception as e:
            logger.error(f"Error in OpenAI streaming: {e}")
            raise

    async def get_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = None,
        max_tokens: int = None,
    ) -> str:
        """
        Get a complete chat response from OpenAI (non-streaming)

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Optional temperature override
            max_tokens: Optional max_tokens override

        Returns:
            str: The complete response content
        """
        try:
            logger.info(f"Making OpenAI request with model: {self.model}")

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                stream=False,
            )

            content = response.choices[0].message.content
            logger.info("OpenAI request completed successfully")
            return content

        except Exception as e:
            logger.error(f"Error in OpenAI request: {e}")
            raise


# Global OpenAI service instance
openai_service = OpenAIService()

