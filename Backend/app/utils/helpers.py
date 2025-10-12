"""
Shared helper utilities to eliminate code duplication
"""
from typing import Dict, Any, Optional
from datetime import datetime
from app.schemas.websocket import MessageType


def calculate_execution_time_ms(start_time: datetime) -> float:
    """
    Calculate elapsed time in milliseconds from a start time
    
    Args:
        start_time: Start datetime
        
    Returns:
        Elapsed time in milliseconds
    """
    return (datetime.now() - start_time).total_seconds() * 1000


def get_current_timestamp() -> str:
    """
    Get current UTC timestamp in ISO format
    
    Returns:
        ISO formatted timestamp string
    """
    return datetime.utcnow().isoformat()


def build_websocket_message(
    message_type: MessageType,
    data: Dict[str, Any],
    timestamp: Optional[str] = None
) -> Dict[str, Any]:
    """
    Build a standardized WebSocket message
    
    Args:
        message_type: Type of message (from MessageType enum)
        data: Message data payload
        timestamp: Optional timestamp (uses current time if not provided)
        
    Returns:
        Formatted WebSocket message dictionary
    """
    return {
        "type": message_type,
        "data": data,
        "timestamp": timestamp or get_current_timestamp(),
    }


def build_error_message(
    error: str,
    code: str = "ERROR",
    timestamp: Optional[str] = None
) -> Dict[str, Any]:
    """
    Build a standardized error message for WebSocket
    
    Args:
        error: Error message text
        code: Error code
        timestamp: Optional timestamp
        
    Returns:
        Formatted error message
    """
    return build_websocket_message(
        MessageType.ERROR,
        {"error": error, "code": code},
        timestamp
    )


def build_system_message(
    message: str,
    level: str = "info",
    timestamp: Optional[str] = None
) -> Dict[str, Any]:
    """
    Build a standardized system message for WebSocket
    
    Args:
        message: System message text
        level: Message level (info, warning, error)
        timestamp: Optional timestamp
        
    Returns:
        Formatted system message
    """
    return build_websocket_message(
        MessageType.SYSTEM,
        {"message": message, "level": level},
        timestamp
    )


def extract_path_parameters(path_template: str) -> list[str]:
    """
    Extract parameter names from a path template
    
    Args:
        path_template: Path with parameters like "/api/v1/invoices/{invoice_id}"
        
    Returns:
        List of parameter names
    """
    import re
    return re.findall(r'\{(\w+)\}', path_template)

