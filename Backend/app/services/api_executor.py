"""API Executor - Executes API calls based on classification results"""
from typing import Dict, Any, Optional
from pydantic import BaseModel
import httpx
from datetime import date, datetime

from app.services.api_registry import api_registry
from app.core.config import settings
from app.utils.logger import logger
from app.utils.helpers import calculate_execution_time_ms, extract_path_parameters


class ExecutionResult(BaseModel):
    """Result of API execution"""
    success: bool
    status_code: Optional[int] = None
    data: Optional[Any] = None
    error: Optional[str] = None
    execution_time_ms: Optional[float] = None


class APIExecutor:
    """
    Executes API calls to internal endpoints
    Handles HTTP requests, authentication, and response processing
    """

    def __init__(self):
        self.api_registry = api_registry
        self.base_url = f"http://{settings.HOST}:{settings.PORT}"

    async def execute(
        self,
        endpoint_id: str,
        parameters: Dict[str, Any],
        auth_token: Optional[str] = None
    ) -> ExecutionResult:
        """
        Execute an API call

        Args:
            endpoint_id: The API endpoint ID from the registry
            parameters: Parameters to pass to the API
            auth_token: Optional authentication token

        Returns:
            ExecutionResult with response data or error
        """
        start_time = datetime.now()

        try:
            # Get endpoint definition
            endpoint = self.api_registry.get_endpoint(endpoint_id)
            if not endpoint:
                return ExecutionResult(
                    success=False,
                    error=f"Endpoint '{endpoint_id}' not found in registry"
                )

            # Build the full URL and prepare request
            url = self._build_url(endpoint.path, parameters)
            headers = self._build_headers(auth_token)

            # Separate path parameters from query/body parameters
            path_params, request_params = self._separate_parameters(endpoint.path, parameters)

            logger.info(f"Executing {endpoint.method} {url}")
            logger.info(f"Parameters: {request_params}")

            # Execute the HTTP request
            async with httpx.AsyncClient(timeout=30.0) as client:
                if endpoint.method == "GET":
                    response = await client.get(url, headers=headers, params=request_params)
                elif endpoint.method == "POST":
                    response = await client.post(url, headers=headers, json=request_params)
                elif endpoint.method == "PUT":
                    response = await client.put(url, headers=headers, json=request_params)
                elif endpoint.method == "DELETE":
                    response = await client.delete(url, headers=headers)
                else:
                    return ExecutionResult(
                        success=False,
                        error=f"Unsupported HTTP method: {endpoint.method}"
                    )

            # Calculate execution time
            execution_time = calculate_execution_time_ms(start_time)

            # Process response
            if response.status_code >= 200 and response.status_code < 300:
                try:
                    data = response.json() if response.content else None
                except Exception:
                    data = response.text

                return ExecutionResult(
                    success=True,
                    status_code=response.status_code,
                    data=data,
                    execution_time_ms=execution_time
                )
            else:
                error_message = f"API returned status {response.status_code}"
                try:
                    error_data = response.json()
                    if "detail" in error_data:
                        detail = error_data["detail"]
                        # Handle both string and list formats
                        if isinstance(detail, list):
                            # Format validation errors as a readable string
                            error_parts = []
                            for err in detail:
                                if isinstance(err, dict):
                                    loc = err.get("loc", [])
                                    msg = err.get("msg", "Unknown error")
                                    # Format: field_name: error message
                                    field = ".".join(str(x) for x in loc) if loc else "unknown"
                                    error_parts.append(f"{field}: {msg}")
                                else:
                                    error_parts.append(str(err))
                            error_message = "; ".join(error_parts)
                        else:
                            error_message = str(detail)
                except Exception:
                    error_message = f"{error_message}: {response.text}"

                return ExecutionResult(
                    success=False,
                    status_code=response.status_code,
                    error=error_message,
                    execution_time_ms=execution_time
                )

        except httpx.TimeoutException:
            execution_time = calculate_execution_time_ms(start_time)
            return ExecutionResult(
                success=False,
                error="Request timeout",
                execution_time_ms=execution_time
            )
        except httpx.ConnectError as e:
            execution_time = calculate_execution_time_ms(start_time)
            return ExecutionResult(
                success=False,
                error=f"Connection error: {str(e)}",
                execution_time_ms=execution_time
            )
        except Exception as e:
            execution_time = calculate_execution_time_ms(start_time)
            logger.error(f"Error executing API call: {e}")
            return ExecutionResult(
                success=False,
                error=f"Execution error: {str(e)}",
                execution_time_ms=execution_time
            )

    def _build_url(self, path_template: str, parameters: Dict[str, Any]) -> str:
        """Build the full URL by replacing path parameters"""
        url = path_template

        # Replace path parameters (e.g., {invoice_id})
        path_params = extract_path_parameters(path_template)
        for param in path_params:
            if param in parameters:
                value = parameters[param]
                url = url.replace(f"{{{param}}}", str(value))

        # Add base URL
        full_url = f"{self.base_url}{url}"
        return full_url

    def _build_headers(self, auth_token: Optional[str] = None) -> Dict[str, str]:
        """Build request headers"""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        return headers

    def _separate_parameters(
        self,
        path_template: str,
        parameters: Dict[str, Any]
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Separate path parameters from query/body parameters

        Returns:
            Tuple of (path_params, request_params)
        """
        path_params_names = extract_path_parameters(path_template)

        path_params = {}
        request_params = {}

        for key, value in parameters.items():
            # Skip None values - let the API use defaults
            if value is None:
                continue
            
            # Skip empty strings unless they're intentional
            if isinstance(value, str) and not value.strip():
                continue
            
            # Convert date objects to strings
            if isinstance(value, (date, datetime)):
                value = value.isoformat()

            if key in path_params_names:
                path_params[key] = value
            else:
                request_params[key] = value

        return path_params, request_params


# Global API executor instance
api_executor = APIExecutor()
