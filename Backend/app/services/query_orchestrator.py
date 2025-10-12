"""Query Orchestrator - Main orchestration layer for natural language queries"""
from typing import Dict, Any, Optional
from pydantic import BaseModel
from datetime import datetime

from app.services.query_classifier import query_classifier, ClassificationResult
from app.services.parameter_resolver import parameter_resolver
from app.services.api_executor import api_executor, ExecutionResult
from app.services.llm_service import llm_service
from app.utils.logger import logger


class QueryResult(BaseModel):
    """Complete result of processing a natural language query"""
    query: str
    classification: ClassificationResult
    execution: Optional[ExecutionResult] = None
    formatted_response: str
    metadata: Dict[str, Any] = {}
    processing_time_ms: float


class QueryOrchestrator:
    """
    Main orchestrator for natural language query processing
    Coordinates classification, parameter resolution, execution, and response formatting
    """

    def __init__(self):
        self.classifier = query_classifier
        self.resolver = parameter_resolver
        self.executor = api_executor

    async def process_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        auth_token: Optional[str] = None
    ) -> QueryResult:
        """
        Process a natural language query end-to-end

        Args:
            query: The user's natural language query
            context: Optional context (user info, conversation history, etc.)
            auth_token: Optional authentication token for API calls

        Returns:
            QueryResult with classification, execution results, and formatted response
        """
        start_time = datetime.now()

        try:
            logger.info(f"Processing query: {query}")

            # Step 1: Classify the query
            classification = await self.classifier.classify(query, context)
            logger.info(f"Classification: {classification.model_dump()}")

            # Check classification confidence
            if classification.confidence < 0.5:
                return QueryResult(
                    query=query,
                    classification=classification,
                    execution=None,
                    formatted_response=self._format_low_confidence_response(classification),
                    metadata={"low_confidence": True},
                    processing_time_ms=self._calculate_time(start_time)
                )

            # Step 2: Resolve parameters
            resolver_result = await self.resolver.resolve_parameters(
                endpoint_id=classification.endpoint_id,
                parameters=classification.parameters,
                missing_parameters=classification.missing_parameters,
                context=context
            )

            logger.info(f"Parameter resolution: {resolver_result.model_dump()}")

            # Check if we have all required parameters
            if resolver_result.still_missing:
                return QueryResult(
                    query=query,
                    classification=classification,
                    execution=None,
                    formatted_response=self._format_missing_params_response(
                        resolver_result.still_missing
                    ),
                    metadata={
                        "missing_parameters": resolver_result.still_missing,
                        "needs_clarification": True
                    },
                    processing_time_ms=self._calculate_time(start_time)
                )

            # Step 3: Execute the API call
            execution = await self.executor.execute(
                endpoint_id=classification.endpoint_id,
                parameters=resolver_result.parameters,
                auth_token=auth_token
            )

            logger.info(f"Execution result: success={execution.success}, status={execution.status_code}")

            # Step 4: Format the response
            if execution.success:
                formatted_response = await self._format_success_response(
                    query=query,
                    classification=classification,
                    execution=execution,
                    parameters=resolver_result.parameters
                )
            else:
                formatted_response = self._format_error_response(execution)

            # Build metadata
            metadata = {
                "intent": classification.intent,
                "endpoint": classification.endpoint_id,
                "confidence": classification.confidence,
                "execution_time_ms": execution.execution_time_ms,
                "transformations": resolver_result.transformations
            }

            return QueryResult(
                query=query,
                classification=classification,
                execution=execution,
                formatted_response=formatted_response,
                metadata=metadata,
                processing_time_ms=self._calculate_time(start_time)
            )

        except Exception as e:
            logger.error(f"Error processing query: {e}")
            import traceback
            logger.error(traceback.format_exc())

            return QueryResult(
                query=query,
                classification=ClassificationResult(
                    intent="error",
                    endpoint_id="error",
                    confidence=0.0,
                    parameters={},
                    missing_parameters=[]
                ),
                execution=None,
                formatted_response=f"Sorry, I encountered an error processing your request: {str(e)}",
                metadata={"error": str(e)},
                processing_time_ms=self._calculate_time(start_time)
            )

    async def _format_success_response(
        self,
        query: str,
        classification: ClassificationResult,
        execution: ExecutionResult,
        parameters: Dict[str, Any]
    ) -> str:
        """Format a successful execution response using LLM"""
        try:
            # Build context for the LLM
            context = {
                "user_query": query,
                "intent": classification.intent,
                "parameters": parameters,
                "api_response": execution.data
            }

            # Create a prompt for formatting
            prompt = f"""You are a helpful assistant. Format the following API response into a clear, conversational message for the user.

User asked: "{query}"

API Response Data:
{execution.data}

Instructions:
- Present the information in a clear, natural way
- If it's a list, format it nicely with numbers or bullets
- Include relevant details like invoice numbers, amounts, dates, status
- Be concise but informative
- Use a friendly, professional tone
- If there are many results, mention the total count

Provide ONLY the formatted response text, no extra commentary."""

            messages = [
                {"role": "system", "content": "You are a helpful assistant that formats API responses for users."},
                {"role": "user", "content": prompt}
            ]

            formatted_response = await llm_service.get_chat_completion(
                messages=messages,
                temperature=0.7
            )

            return formatted_response.strip()

        except Exception as e:
            logger.error(f"Error formatting response with LLM: {e}")
            # Fallback to simple formatting
            return self._simple_format_response(execution.data)

    def _simple_format_response(self, data: Any) -> str:
        """Simple fallback formatting without LLM"""
        if data is None:
            return "Operation completed successfully."

        if isinstance(data, dict):
            # Check if it's a list response
            if "total" in data and "invoices" in data:
                total = data["total"]
                invoices = data["invoices"]
                if total == 0:
                    return "No invoices found."

                result = f"Found {total} invoice(s):\n\n"
                for i, inv in enumerate(invoices[:10], 1):  # Show max 10
                    result += f"{i}. Invoice #{inv.get('invoice_number', 'N/A')} - "
                    result += f"{inv.get('client_name', 'Unknown')} - "
                    result += f"${inv.get('amount', 0):.2f} - "
                    result += f"Status: {inv.get('status', 'unknown')}\n"

                if total > 10:
                    result += f"\n... and {total - 10} more"

                return result

            # Single invoice response
            if "invoice_number" in data:
                return f"Invoice #{data['invoice_number']}: {data['client_name']} - ${data['amount']:.2f} - Status: {data['status']}"

        return f"Result: {str(data)}"

    def _format_error_response(self, execution: ExecutionResult) -> str:
        """Format an error response"""
        if execution.error:
            return f"I encountered an error: {execution.error}"
        return "Sorry, I couldn't complete that request."

    def _format_low_confidence_response(self, classification: ClassificationResult) -> str:
        """Format response for low confidence classification"""
        return (
            f"I'm not quite sure what you're asking for (confidence: {classification.confidence:.0%}). "
            f"Could you rephrase your request? For example, try asking:\n"
            f"- 'Get me the latest invoices'\n"
            f"- 'Show invoice 123'\n"
            f"- 'List paid invoices'"
        )

    def _format_missing_params_response(self, missing_params: list[str]) -> str:
        """Format response for missing required parameters"""
        params_str = ", ".join(missing_params)
        return (
            f"I need some additional information to complete your request. "
            f"Please provide: {params_str}"
        )

    def _calculate_time(self, start_time: datetime) -> float:
        """Calculate elapsed time in milliseconds"""
        return (datetime.now() - start_time).total_seconds() * 1000


# Global orchestrator instance
query_orchestrator = QueryOrchestrator()
