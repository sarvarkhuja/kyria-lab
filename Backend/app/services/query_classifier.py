"""Query Classification - Extract intent and entities from natural language queries"""
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
import json
import re
from datetime import datetime, date

from app.services.llm_service import llm_service
from app.services.api_registry import api_registry
from app.utils.logger import logger


class ClassificationResult(BaseModel):
    """Result of query classification"""
    intent: str = Field(..., description="The detected intent (e.g., 'list_invoices', 'get_invoice')")
    endpoint_id: str = Field(..., description="The API endpoint that can fulfill this intent")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score (0-1)")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Extracted parameters")
    missing_parameters: List[str] = Field(default_factory=list, description="Required parameters that are missing")
    reasoning: Optional[str] = Field(None, description="Explanation of the classification")


class QueryClassifier:
    """
    Classifies natural language queries and extracts structured parameters
    Uses LLM to understand intent and map to API endpoints
    """

    def __init__(self):
        self.api_registry = api_registry

    async def classify(self, query: str, context: Optional[Dict[str, Any]] = None) -> ClassificationResult:
        """
        Classify a natural language query

        Args:
            query: The user's natural language query
            context: Optional context (e.g., user info, conversation history)

        Returns:
            ClassificationResult with intent, endpoint, and parameters
        """
        try:
            # Build the prompt for the LLM
            prompt = self._build_classification_prompt(query, context)

            # Get LLM response
            messages = [
                {"role": "system", "content": "You are an expert at analyzing user queries and mapping them to API calls. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ]

            response = await llm_service.get_chat_completion(
                messages=messages,
                temperature=0.3  # Lower temperature for more consistent structured output
            )

            logger.info(f"LLM Classification Response: {response}")

            # Parse the response
            result = self._parse_llm_response(response, query)

            # Validate and enrich the result
            result = self._validate_and_enrich(result)

            return result

        except Exception as e:
            logger.error(f"Error classifying query '{query}': {e}")
            # Return a fallback classification
            return ClassificationResult(
                intent="unknown",
                endpoint_id="unknown",
                confidence=0.0,
                parameters={},
                missing_parameters=[],
                reasoning=f"Error during classification: {str(e)}"
            )

    def _build_classification_prompt(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Build the prompt for LLM classification"""

        # Get API schema
        api_schema = self.api_registry.get_schema_for_llm()

        # Build context string
        context_str = ""
        if context:
            context_str = f"\n\nContext:\n{json.dumps(context, indent=2)}"

        prompt = f"""Analyze the following user query and determine:
1. The user's intent
2. Which API endpoint should be called
3. What parameters can be extracted from the query
4. What required parameters are missing

User Query: "{query}"{context_str}

Available APIs:
{json.dumps(api_schema, indent=2)}

Instructions:
- Match the query to the most appropriate endpoint based on intents and examples
- Extract any parameters mentioned in the query (dates, names, numbers, status values, etc.)
- Consider parameter aliases when extracting values
- For date-related queries like "latest", "recent", assume sorting by date descending with appropriate limit
- Today's date is {datetime.now().strftime('%Y-%m-%d')} for reference
- Identify any required parameters that are missing from the query

Respond with ONLY a JSON object in this exact format (no markdown, no extra text):
{{
    "intent": "the_intent_name",
    "endpoint_id": "the.endpoint.id",
    "confidence": 0.95,
    "parameters": {{
        "param_name": "param_value"
    }},
    "missing_parameters": ["param1", "param2"],
    "reasoning": "brief explanation of why this endpoint was chosen"
}}"""

        return prompt

    def _parse_llm_response(self, response: str, original_query: str) -> ClassificationResult:
        """Parse the LLM response into a ClassificationResult"""
        try:
            # Try to extract JSON from response (in case LLM adds extra text)
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                response = json_match.group(0)

            # Parse JSON
            data = json.loads(response)

            # Convert to ClassificationResult
            return ClassificationResult(
                intent=data.get("intent", "unknown"),
                endpoint_id=data.get("endpoint_id", "unknown"),
                confidence=float(data.get("confidence", 0.5)),
                parameters=data.get("parameters", {}),
                missing_parameters=data.get("missing_parameters", []),
                reasoning=data.get("reasoning")
            )

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {response}")
            logger.error(f"JSON Error: {e}")

            # Try to extract intent manually as fallback
            return self._fallback_classification(original_query)

        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
            return self._fallback_classification(original_query)

    def _fallback_classification(self, query: str) -> ClassificationResult:
        """Fallback classification using simple pattern matching"""
        query_lower = query.lower()

        # Simple keyword-based classification
        if any(word in query_lower for word in ["list", "show", "get", "all", "latest", "recent"]):
            if "invoice" in query_lower:
                return ClassificationResult(
                    intent="list_invoices",
                    endpoint_id="invoice.list",
                    confidence=0.6,
                    parameters={"limit": 10},
                    missing_parameters=[],
                    reasoning="Fallback: Detected list/show keywords with invoice"
                )

        return ClassificationResult(
            intent="unknown",
            endpoint_id="unknown",
            confidence=0.0,
            parameters={},
            missing_parameters=[],
            reasoning="Fallback: Could not determine intent"
        )

    def _validate_and_enrich(self, result: ClassificationResult) -> ClassificationResult:
        """Validate the classification result and enrich with additional info"""

        # Get the endpoint definition
        endpoint = self.api_registry.get_endpoint(result.endpoint_id)

        if not endpoint:
            logger.warning(f"Endpoint '{result.endpoint_id}' not found in registry")
            result.confidence *= 0.5  # Reduce confidence
            return result

        # Check for missing required parameters
        missing = []
        for param in endpoint.parameters:
            if param.required and param.name not in result.parameters:
                # Check if any alias is present
                alias_found = any(alias in result.parameters for alias in param.aliases)
                if not alias_found:
                    missing.append(param.name)

        result.missing_parameters = missing

        # Normalize parameter names (handle aliases)
        normalized_params = {}
        for param_def in endpoint.parameters:
            # Check if parameter or any of its aliases are in the extracted parameters
            for key in [param_def.name] + param_def.aliases:
                if key in result.parameters:
                    normalized_params[param_def.name] = result.parameters[key]
                    break

            # Add default values for missing optional parameters
            if param_def.name not in normalized_params and param_def.default is not None:
                normalized_params[param_def.name] = param_def.default

        result.parameters = normalized_params

        return result


# Global query classifier instance
query_classifier = QueryClassifier()
