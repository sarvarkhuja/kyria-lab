"""Parameter Resolver - Resolves missing parameters and performs data transformations"""
from typing import Dict, List, Optional, Any
from datetime import datetime, date
from pydantic import BaseModel
import re

from app.services.api_registry import api_registry, APIEndpoint, ParameterType
from app.utils.logger import logger


class ResolverResult(BaseModel):
    """Result of parameter resolution"""
    parameters: Dict[str, Any]
    still_missing: List[str]
    transformations: Dict[str, str]  # parameter -> transformation description


class ParameterResolver:
    """
    Resolves missing parameters and performs data type transformations
    Can perform lookups (e.g., client_name -> client_id) if needed
    """

    def __init__(self):
        self.api_registry = api_registry

    async def resolve_parameters(
        self,
        endpoint_id: str,
        parameters: Dict[str, Any],
        missing_parameters: List[str],
        context: Optional[Dict[str, Any]] = None
    ) -> ResolverResult:
        """
        Resolve missing parameters and transform values

        Args:
            endpoint_id: The API endpoint ID
            parameters: Already extracted parameters
            missing_parameters: List of missing required parameters
            context: Optional context for resolution (user info, etc.)

        Returns:
            ResolverResult with resolved parameters
        """
        try:
            endpoint = self.api_registry.get_endpoint(endpoint_id)
            if not endpoint:
                logger.error(f"Endpoint '{endpoint_id}' not found")
                return ResolverResult(
                    parameters=parameters,
                    still_missing=missing_parameters,
                    transformations={}
                )

            resolved_params = parameters.copy()
            transformations = {}
            still_missing = []

            # Transform existing parameters to correct types
            for param_name, param_value in parameters.items():
                param_def = self._get_parameter_definition(endpoint, param_name)
                if param_def:
                    try:
                        transformed_value, transformation = self._transform_parameter(
                            param_value, param_def
                        )
                        resolved_params[param_name] = transformed_value
                        if transformation:
                            transformations[param_name] = transformation
                    except Exception as e:
                        logger.error(f"Error transforming parameter {param_name}: {e}")

            # Try to resolve missing parameters
            for param_name in missing_parameters:
                param_def = self._get_parameter_definition(endpoint, param_name)
                if not param_def:
                    still_missing.append(param_name)
                    continue

                # Try context-based resolution
                if context and param_name in context:
                    resolved_params[param_name] = context[param_name]
                    transformations[param_name] = "Resolved from context"
                    continue

                # Try to resolve from related parameters
                resolved_value = await self._resolve_from_related_params(
                    param_def, resolved_params, context
                )

                if resolved_value is not None:
                    resolved_params[param_name] = resolved_value
                    transformations[param_name] = "Resolved from related parameters"
                else:
                    still_missing.append(param_name)

            return ResolverResult(
                parameters=resolved_params,
                still_missing=still_missing,
                transformations=transformations
            )

        except Exception as e:
            logger.error(f"Error resolving parameters: {e}")
            return ResolverResult(
                parameters=parameters,
                still_missing=missing_parameters,
                transformations={}
            )

    def _get_parameter_definition(self, endpoint: APIEndpoint, param_name: str):
        """Get parameter definition from endpoint, checking aliases"""
        for param in endpoint.parameters:
            if param.name == param_name or param_name in param.aliases:
                return param
        return None

    def _transform_parameter(self, value: Any, param_def) -> tuple[Any, Optional[str]]:
        """
        Transform a parameter value to the correct type

        Returns:
            Tuple of (transformed_value, transformation_description)
        """
        try:
            if param_def.type == ParameterType.INTEGER:
                # Handle string numbers
                if isinstance(value, str):
                    # Extract number from string
                    match = re.search(r'\d+', value)
                    if match:
                        return int(match.group(0)), f"Extracted integer from '{value}'"
                return int(value), None

            elif param_def.type == ParameterType.FLOAT:
                if isinstance(value, str):
                    # Remove currency symbols and commas
                    cleaned = re.sub(r'[$,€£¥]', '', value)
                    match = re.search(r'[\d.]+', cleaned)
                    if match:
                        return float(match.group(0)), f"Extracted float from '{value}'"
                return float(value), None

            elif param_def.type == ParameterType.DATE:
                if isinstance(value, date):
                    return value, None
                if isinstance(value, datetime):
                    return value.date(), "Converted datetime to date"
                if isinstance(value, str):
                    # Try to parse common date formats
                    return self._parse_date_string(value)

            elif param_def.type == ParameterType.ENUM:
                # Normalize enum values
                if isinstance(value, str):
                    value_lower = value.lower()
                    # Check if it matches any enum value
                    if param_def.enum_values:
                        for enum_val in param_def.enum_values:
                            if value_lower == enum_val.lower():
                                return enum_val, None
                            # Check partial matches
                            if value_lower in enum_val.lower() or enum_val.lower() in value_lower:
                                return enum_val, f"Matched '{value}' to enum '{enum_val}'"
                return value, None

            elif param_def.type == ParameterType.BOOLEAN:
                if isinstance(value, str):
                    value_lower = value.lower()
                    if value_lower in ['true', 'yes', 'y', '1', 'on']:
                        return True, f"Converted '{value}' to True"
                    if value_lower in ['false', 'no', 'n', '0', 'off']:
                        return False, f"Converted '{value}' to False"
                return bool(value), None

            elif param_def.type == ParameterType.STRING:
                return str(value), None

            return value, None

        except Exception as e:
            logger.error(f"Error transforming value '{value}' to type {param_def.type}: {e}")
            return value, None

    def _parse_date_string(self, date_str: str) -> tuple[date, str]:
        """Parse a date string into a date object"""
        date_str = date_str.strip()

        # Common date formats
        formats = [
            '%Y-%m-%d',
            '%d-%m-%Y',
            '%m/%d/%Y',
            '%d/%m/%Y',
            '%Y/%m/%d',
            '%B %d, %Y',
            '%b %d, %Y',
            '%d %B %Y',
            '%d %b %Y'
        ]

        for fmt in formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt).date()
                return parsed_date, f"Parsed date from '{date_str}' using format '{fmt}'"
            except ValueError:
                continue

        # Handle relative dates
        date_str_lower = date_str.lower()
        if 'today' in date_str_lower:
            return date.today(), "Resolved 'today' to current date"
        elif 'tomorrow' in date_str_lower:
            from datetime import timedelta
            return date.today() + timedelta(days=1), "Resolved 'tomorrow'"
        elif 'yesterday' in date_str_lower:
            from datetime import timedelta
            return date.today() - timedelta(days=1), "Resolved 'yesterday'"

        raise ValueError(f"Could not parse date string: {date_str}")

    async def _resolve_from_related_params(
        self,
        param_def,
        existing_params: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Any]:
        """
        Try to resolve a parameter from related parameters
        For example: client_name -> client_id lookup
        """

        # Example: If we need client_id but have client_name, we could do a lookup
        # This is where you'd integrate with your database to resolve references

        # For now, we'll just return None to indicate we can't resolve it
        # In a full implementation, you would:
        # 1. Check if param_def.name == "client_id" and "client_name" in existing_params
        # 2. Query the database to find the client by name
        # 3. Return the client_id

        return None


# Global parameter resolver instance
parameter_resolver = ParameterResolver()
