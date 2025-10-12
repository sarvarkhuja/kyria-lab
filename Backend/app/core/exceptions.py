"""
Custom exceptions for better error handling
"""
from typing import Optional, Any


class AppException(Exception):
    """Base exception for application errors"""

    def __init__(self, message: str, code: Optional[str] = None, details: Optional[Any] = None):
        self.message = message
        self.code = code or self.__class__.__name__
        self.details = details
        super().__init__(self.message)


class AuthenticationError(AppException):
    """Raised when authentication fails"""
    pass


class ValidationError(AppException):
    """Raised when validation fails"""
    pass


class QueryProcessingError(AppException):
    """Raised when query processing fails"""
    pass


class LLMError(AppException):
    """Raised when LLM service encounters an error"""
    pass


class DatabaseError(AppException):
    """Raised when database operations fail"""
    pass


class WebSocketError(AppException):
    """Raised for WebSocket-specific errors"""
    pass


class RateLimitError(AppException):
    """Raised when rate limit is exceeded"""
    pass
