from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # App Info
    APP_NAME: str = "Offline Helper API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    RELOAD: bool = True

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/chatbot_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT Authentication
    SECRET_KEY: str = "your-super-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # LLM Provider Selection
    LLM_PROVIDER: str = "ollama"  # Options: "openai", "vllm", or "ollama"

    # Ollama Configuration (Best for macOS)
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_MAX_TOKENS: int = 2048
    OLLAMA_TEMPERATURE: float = 0.7
    OLLAMA_TIMEOUT: int = 120
    OLLAMA_TOP_P: float = 0.9
    OLLAMA_FREQUENCY_PENALTY: float = 0.0
    OLLAMA_PRESENCE_PENALTY: float = 0.0

    # vLLM Configuration
    VLLM_BASE_URL: str = "http://localhost:8001"
    VLLM_MODEL: str = "meta-llama/Meta-Llama-3-8B-Instruct"
    VLLM_MAX_TOKENS: int = 2048
    VLLM_TEMPERATURE: float = 0.7
    VLLM_TIMEOUT: int = 60
    VLLM_TOP_P: float = 0.9
    VLLM_FREQUENCY_PENALTY: float = 0.0
    VLLM_PRESENCE_PENALTY: float = 0.0

    # OpenAI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_MAX_TOKENS: int = 2048
    OPENAI_TEMPERATURE: float = 0.7

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_ENABLED: bool = True

    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_MESSAGE_SIZE: int = 1048576  # 1MB

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"  # Ignore extra environment variables not defined in the model
    )


settings = Settings()
