"""API Registry - Central repository of available API endpoints and their metadata"""
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum


class ParameterType(str, Enum):
    """Parameter data types"""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    ENUM = "enum"


class APIParameter(BaseModel):
    """Definition of an API parameter"""
    name: str = Field(..., description="Parameter name")
    type: ParameterType = Field(..., description="Parameter data type")
    required: bool = Field(default=False, description="Whether parameter is required")
    description: str = Field(..., description="Parameter description")
    enum_values: Optional[List[str]] = Field(None, description="Possible values for enum type")
    default: Optional[Any] = Field(None, description="Default value if not provided")
    aliases: List[str] = Field(default_factory=list, description="Alternative names for this parameter")


class APIEndpoint(BaseModel):
    """Definition of an API endpoint"""
    endpoint_id: str = Field(..., description="Unique identifier for the endpoint")
    path: str = Field(..., description="API path (e.g., /api/invoices)")
    method: str = Field(..., description="HTTP method (GET, POST, PUT, DELETE)")
    description: str = Field(..., description="Human-readable description of what this endpoint does")
    parameters: List[APIParameter] = Field(default_factory=list, description="Parameters this endpoint accepts")
    response_type: str = Field(..., description="Type of response returned")
    intents: List[str] = Field(..., description="Natural language intents this endpoint can fulfill")
    examples: List[str] = Field(default_factory=list, description="Example queries that map to this endpoint")


class APIRegistry:
    """
    Central registry of all available API endpoints
    Maps natural language intents to API calls
    """

    def __init__(self):
        self.endpoints: Dict[str, APIEndpoint] = {}
        self._initialize_endpoints()

    def _initialize_endpoints(self):
        """Initialize the registry with available endpoints"""

        # Invoice List Endpoint
        self.register_endpoint(APIEndpoint(
            endpoint_id="invoice.list",
            path="/api/v1/invoices",
            method="GET",
            description="List invoices with optional filtering and pagination",
            parameters=[
                APIParameter(
                    name="skip",
                    type=ParameterType.INTEGER,
                    required=False,
                    description="Number of records to skip for pagination",
                    default=0,
                    aliases=["offset", "start"]
                ),
                APIParameter(
                    name="limit",
                    type=ParameterType.INTEGER,
                    required=False,
                    description="Maximum number of records to return",
                    default=10,
                    aliases=["max", "count", "number"]
                ),
                APIParameter(
                    name="status",
                    type=ParameterType.ENUM,
                    required=False,
                    description="Filter by invoice status",
                    enum_values=["draft", "sent", "paid", "cancelled"],
                    aliases=["invoice_status", "state"]
                ),
                APIParameter(
                    name="client_name",
                    type=ParameterType.STRING,
                    required=False,
                    description="Filter by client name (partial match)",
                    aliases=["client", "customer", "customer_name"]
                )
            ],
            response_type="InvoiceListResponse",
            intents=[
                "list_invoices",
                "get_invoices",
                "show_invoices",
                "find_invoices",
                "search_invoices",
                "fetch_invoices"
            ],
            examples=[
                "Get me the latest invoices",
                "Show all invoices",
                "List invoices for client X",
                "Find paid invoices",
                "Get 5 recent invoices",
                "Show draft invoices"
            ]
        ))

        # Invoice Get by ID Endpoint
        self.register_endpoint(APIEndpoint(
            endpoint_id="invoice.get",
            path="/api/v1/invoices/{invoice_id}",
            method="GET",
            description="Get a specific invoice by ID",
            parameters=[
                APIParameter(
                    name="invoice_id",
                    type=ParameterType.INTEGER,
                    required=True,
                    description="The unique identifier of the invoice",
                    aliases=["id", "invoice_number"]
                )
            ],
            response_type="InvoiceResponse",
            intents=[
                "get_invoice",
                "show_invoice",
                "find_invoice",
                "fetch_invoice",
                "retrieve_invoice"
            ],
            examples=[
                "Get invoice 123",
                "Show me invoice number 456",
                "Find invoice with id 789",
                "Retrieve invoice 101"
            ]
        ))

        # Invoice Create Endpoint
        self.register_endpoint(APIEndpoint(
            endpoint_id="invoice.create",
            path="/api/v1/invoices",
            method="POST",
            description="Create a new invoice",
            parameters=[
                APIParameter(
                    name="invoice_number",
                    type=ParameterType.STRING,
                    required=True,
                    description="Unique invoice number",
                    aliases=["number", "invoice_id"]
                ),
                APIParameter(
                    name="client_name",
                    type=ParameterType.STRING,
                    required=True,
                    description="Name of the client",
                    aliases=["client", "customer", "customer_name"]
                ),
                APIParameter(
                    name="amount",
                    type=ParameterType.FLOAT,
                    required=True,
                    description="Invoice amount (must be positive)",
                    aliases=["total", "price", "cost"]
                ),
                APIParameter(
                    name="issue_date",
                    type=ParameterType.DATE,
                    required=True,
                    description="Invoice issue date",
                    aliases=["date", "created_date"]
                ),
                APIParameter(
                    name="due_date",
                    type=ParameterType.DATE,
                    required=True,
                    description="Payment due date",
                    aliases=["payment_date", "deadline"]
                ),
                APIParameter(
                    name="status",
                    type=ParameterType.ENUM,
                    required=False,
                    description="Invoice status",
                    enum_values=["draft", "sent", "paid", "cancelled"],
                    default="draft",
                    aliases=["state"]
                ),
                APIParameter(
                    name="notes",
                    type=ParameterType.STRING,
                    required=False,
                    description="Optional notes",
                    aliases=["comment", "description", "memo"]
                )
            ],
            response_type="InvoiceResponse",
            intents=[
                "create_invoice",
                "add_invoice",
                "new_invoice",
                "make_invoice",
                "generate_invoice"
            ],
            examples=[
                "Create an invoice for client X for $5000 due on 2025-10-15",
                "Add a new invoice",
                "Generate invoice #1001 for Acme Corp",
                "Create invoice for $3200"
            ]
        ))

        # Invoice Update Endpoint
        self.register_endpoint(APIEndpoint(
            endpoint_id="invoice.update",
            path="/api/v1/invoices/{invoice_id}",
            method="PUT",
            description="Update an existing invoice",
            parameters=[
                APIParameter(
                    name="invoice_id",
                    type=ParameterType.INTEGER,
                    required=True,
                    description="The unique identifier of the invoice",
                    aliases=["id"]
                ),
                APIParameter(
                    name="status",
                    type=ParameterType.ENUM,
                    required=False,
                    description="Invoice status",
                    enum_values=["draft", "sent", "paid", "cancelled"],
                    aliases=["state"]
                ),
                APIParameter(
                    name="amount",
                    type=ParameterType.FLOAT,
                    required=False,
                    description="Invoice amount",
                    aliases=["total", "price"]
                ),
                APIParameter(
                    name="due_date",
                    type=ParameterType.DATE,
                    required=False,
                    description="Payment due date",
                    aliases=["deadline"]
                )
            ],
            response_type="InvoiceResponse",
            intents=[
                "update_invoice",
                "modify_invoice",
                "change_invoice",
                "edit_invoice",
                "mark_invoice"
            ],
            examples=[
                "Mark invoice 123 as paid",
                "Update invoice 456 amount to $6000",
                "Change invoice status to sent",
                "Mark invoice as cancelled"
            ]
        ))

        # Invoice Delete Endpoint
        self.register_endpoint(APIEndpoint(
            endpoint_id="invoice.delete",
            path="/api/v1/invoices/{invoice_id}",
            method="DELETE",
            description="Delete an invoice",
            parameters=[
                APIParameter(
                    name="invoice_id",
                    type=ParameterType.INTEGER,
                    required=True,
                    description="The unique identifier of the invoice",
                    aliases=["id"]
                )
            ],
            response_type="None",
            intents=[
                "delete_invoice",
                "remove_invoice",
                "cancel_invoice"
            ],
            examples=[
                "Delete invoice 123",
                "Remove invoice with id 456",
                "Cancel invoice 789"
            ]
        ))

    def register_endpoint(self, endpoint: APIEndpoint):
        """Register a new endpoint in the registry"""
        self.endpoints[endpoint.endpoint_id] = endpoint

    def get_endpoint(self, endpoint_id: str) -> Optional[APIEndpoint]:
        """Get endpoint by ID"""
        return self.endpoints.get(endpoint_id)

    def find_endpoints_by_intent(self, intent: str) -> List[APIEndpoint]:
        """Find all endpoints that can fulfill a given intent"""
        return [
            endpoint for endpoint in self.endpoints.values()
            if intent.lower() in [i.lower() for i in endpoint.intents]
        ]

    def get_all_endpoints(self) -> List[APIEndpoint]:
        """Get all registered endpoints"""
        return list(self.endpoints.values())

    def get_schema_for_llm(self) -> Dict[str, Any]:
        """
        Get a simplified schema representation for LLM prompt
        Returns a dictionary suitable for JSON serialization
        """
        return {
            "endpoints": [
                {
                    "endpoint_id": endpoint.endpoint_id,
                    "description": endpoint.description,
                    "method": endpoint.method,
                    "path": endpoint.path,
                    "intents": endpoint.intents,
                    "parameters": [
                        {
                            "name": param.name,
                            "type": param.type,
                            "required": param.required,
                            "description": param.description,
                            "enum_values": param.enum_values,
                            "aliases": param.aliases
                        }
                        for param in endpoint.parameters
                    ],
                    "examples": endpoint.examples
                }
                for endpoint in self.endpoints.values()
            ]
        }


# Global API registry instance
api_registry = APIRegistry()
