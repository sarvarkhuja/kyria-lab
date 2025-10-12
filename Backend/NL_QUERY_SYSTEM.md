# Natural Language Query System

A comprehensive system for processing natural language queries and automatically executing API calls.

## Overview

This system allows users to interact with your backend APIs using natural language instead of making direct HTTP requests. For example:

**User Input:** "Get me the latest invoices"

**System Output:** Formatted list of recent invoices with details

## Architecture

The system consists of 6 main components:

### 1. API Registry (`app/services/api_registry.py`)
Central repository of all available API endpoints with metadata:
- Endpoint definitions (path, method, parameters)
- Natural language intents each endpoint can fulfill
- Parameter types, descriptions, and aliases
- Example queries for each endpoint

### 2. Query Classifier (`app/services/query_classifier.py`)
Uses LLM to analyze natural language queries:
- Extracts user intent from query text
- Maps intent to appropriate API endpoint
- Extracts parameters mentioned in the query
- Provides confidence score for classification
- Identifies missing required parameters

### 3. Parameter Resolver (`app/services/parameter_resolver.py`)
Handles parameter transformation and resolution:
- Type conversion (string → date, integer, etc.)
- Date parsing (multiple formats supported)
- Enum normalization
- Context-based parameter resolution
- Handles parameter aliases

### 4. API Executor (`app/services/api_executor.py`)
Executes the API calls:
- Builds URLs with path parameters
- Makes HTTP requests (GET, POST, PUT, DELETE)
- Handles authentication
- Returns structured results with timing information

### 5. Query Orchestrator (`app/services/query_orchestrator.py`)
Main coordination layer:
- Orchestrates the entire flow
- Handles low confidence scenarios
- Requests missing parameters
- Formats responses using LLM
- Provides fallback formatting

### 6. WebSocket Integration (`app/api/v1/endpoints/websocket.py`)
Real-time query processing:
- Accepts queries via WebSocket
- Sends processing notifications
- Streams responses back to client
- Handles errors gracefully

## Message Flow

```
┌─────────────┐
│   Frontend  │
└──────┬──────┘
       │
       │ WebSocket: { "type": "query", "data": { "query": "Get me the latest invoices" } }
       │
       ▼
┌──────────────────┐
│  WebSocket       │
│  Handler         │
└──────┬───────────┘
       │
       │ 1. Classify Query
       ▼
┌──────────────────┐
│  Query           │
│  Classifier      │◄─── LLM
└──────┬───────────┘
       │
       │ Intent: "list_invoices", Endpoint: "invoice.list"
       │ Parameters: { "limit": 10, "sort": "date_desc" }
       │
       │ 2. Resolve Parameters
       ▼
┌──────────────────┐
│  Parameter       │
│  Resolver        │
└──────┬───────────┘
       │
       │ Resolved: { "limit": 10, "skip": 0 }
       │
       │ 3. Execute API Call
       ▼
┌──────────────────┐
│  API             │
│  Executor        │───────► GET /api/v1/invoices?limit=10&skip=0
└──────┬───────────┘
       │
       │ Response: { "total": 25, "invoices": [...] }
       │
       │ 4. Format Response
       ▼
┌──────────────────┐
│  Response        │
│  Formatter       │◄─── LLM
└──────┬───────────┘
       │
       │ "Here are the latest 10 invoices: 1. Invoice #1001..."
       │
       ▼
┌──────────────────┐
│  Frontend        │
└──────────────────┘
```

## Supported Queries

The system currently supports invoice-related queries:

### List Invoices
- "Get me the latest invoices"
- "Show all invoices"
- "List invoices for client Acme Corp"
- "Find paid invoices"
- "Get 5 recent invoices"
- "Show draft invoices"

### Get Single Invoice
- "Get invoice 123"
- "Show me invoice number 456"
- "Find invoice with id 789"

### Create Invoice
- "Create an invoice for client X for $5000 due on 2025-10-15"
- "Add a new invoice"
- "Generate invoice #1001 for Acme Corp"

### Update Invoice
- "Mark invoice 123 as paid"
- "Update invoice 456 amount to $6000"
- "Change invoice status to sent"

### Delete Invoice
- "Delete invoice 123"
- "Remove invoice with id 456"

## API Registry Configuration

Each endpoint is registered with:

```python
APIEndpoint(
    endpoint_id="invoice.list",
    path="/api/v1/invoices",
    method="GET",
    description="List invoices with optional filtering",
    parameters=[
        APIParameter(
            name="limit",
            type=ParameterType.INTEGER,
            required=False,
            description="Maximum number of records",
            default=10,
            aliases=["max", "count", "number"]
        ),
        # ... more parameters
    ],
    intents=["list_invoices", "get_invoices", "show_invoices"],
    examples=["Get me the latest invoices", "Show all invoices"]
)
```

## WebSocket Message Format

### Client → Server (Query Request)

```json
{
  "type": "query",
  "data": {
    "query": "Get me the latest invoices",
    "session_id": "abc123",
    "context": {
      "user_preference": "compact_format"
    }
  }
}
```

### Server → Client (Processing Notification)

```json
{
  "type": "query_processing",
  "data": {
    "query": "Get me the latest invoices",
    "session_id": "abc123"
  },
  "timestamp": "2025-10-13T10:30:00.000Z"
}
```

### Server → Client (Query Response)

```json
{
  "type": "query",
  "data": {
    "query": "Get me the latest invoices",
    "intent": "list_invoices",
    "formatted_response": "Here are the latest 10 invoices:\n1. Invoice #1001 - Acme Corp - $5,000.00 - Status: sent\n2. Invoice #1002 - TechCo - $3,200.00 - Status: paid\n...",
    "data": {
      "total": 25,
      "invoices": [
        {
          "id": 1,
          "invoice_number": "INV-1001",
          "client_name": "Acme Corp",
          "amount": 5000.0,
          "status": "sent",
          "issue_date": "2025-10-01",
          "due_date": "2025-10-15"
        }
      ]
    },
    "metadata": {
      "intent": "list_invoices",
      "endpoint": "invoice.list",
      "confidence": 0.95,
      "execution_time_ms": 145.3
    },
    "processing_time_ms": 856.7
  },
  "timestamp": "2025-10-13T10:30:01.000Z"
}
```

### Server → Client (Error)

```json
{
  "type": "error",
  "data": {
    "error": "Failed to process query",
    "code": "QUERY_ERROR"
  },
  "timestamp": "2025-10-13T10:30:01.000Z"
}
```

## Testing

### 1. Test Query Orchestrator (Without Server)

```bash
python scripts/test_query_system.py
```

This script tests the query system components without making actual API calls.

### 2. Test WebSocket Integration (With Server)

First, start the server:
```bash
python -m uvicorn app.main:app --reload
```

Then run the WebSocket test:
```bash
python scripts/test_websocket_query.py
```

You'll need a valid JWT token. Get one by:
1. Register/login via `POST /api/v1/auth/login`
2. Use the `access_token` from the response

### 3. Test with Frontend

Connect from your frontend WebSocket client:

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/ws/chat?token=YOUR_JWT_TOKEN');

ws.onopen = () => {
  // Send query
  ws.send(JSON.stringify({
    type: 'query',
    data: {
      query: 'Get me the latest invoices',
      session_id: 'session-123'
    }
  }));
};

ws.onmessage = (event) => {
  const response = JSON.parse(event.data);

  if (response.type === 'query') {
    console.log('Formatted Response:', response.data.formatted_response);
    console.log('Raw Data:', response.data.data);
  }
};
```

## Adding New Endpoints

To add support for new API endpoints:

1. **Register the endpoint** in `app/services/api_registry.py`:

```python
self.register_endpoint(APIEndpoint(
    endpoint_id="your.endpoint",
    path="/api/v1/your/path",
    method="GET",
    description="What this endpoint does",
    parameters=[
        APIParameter(
            name="param_name",
            type=ParameterType.STRING,
            required=True,
            description="Parameter description",
            aliases=["alt_name"]
        )
    ],
    intents=["intent1", "intent2"],
    examples=["Example query 1", "Example query 2"]
))
```

2. **Test the classification**:

```bash
python scripts/test_query_system.py
```

3. **Update documentation** with new query examples

That's it! The system will automatically:
- Classify queries that match the intents
- Extract parameters
- Execute the API call
- Format the response

## Configuration

The system uses your existing LLM configuration from `.env`:

```env
# LLM Provider (openai, vllm, ollama)
LLM_PROVIDER=vllm

# vLLM Configuration
VLLM_BASE_URL=http://localhost:8001
VLLM_MODEL=meta-llama/Meta-Llama-3-8B-Instruct
```

## Performance Considerations

- **Classification time**: 200-1000ms (depending on LLM)
- **API execution time**: 50-500ms (depending on query)
- **Response formatting**: 200-800ms (LLM-based)
- **Total processing time**: ~500-2500ms

To optimize:
1. Use faster LLM models for classification
2. Cache common query patterns
3. Use simpler formatting for large result sets
4. Implement streaming responses for long operations

## Error Handling

The system handles various error scenarios:

1. **Low Confidence**: Asks user to rephrase
2. **Missing Parameters**: Requests additional information
3. **API Errors**: Returns formatted error message
4. **LLM Errors**: Falls back to simple formatting
5. **Timeout**: Returns timeout error with details

## Security

- Authentication required via JWT token
- API calls inherit user's auth context
- No direct database access from LLM
- Input validation on all parameters
- Rate limiting recommended

## Future Enhancements

- [ ] Multi-step queries (e.g., "Get client X and show their invoices")
- [ ] Query result caching
- [ ] Conversation context (remember previous queries)
- [ ] Query suggestions/autocomplete
- [ ] Analytics and query logging
- [ ] Parameter validation before API call
- [ ] Support for bulk operations
- [ ] Query history and replay
- [ ] Natural language response customization

## Troubleshooting

### "Unknown intent"
- Check if the intent is registered in API Registry
- Add more example queries for better matching
- Lower the confidence threshold if needed

### "Missing parameters"
- Ensure parameter aliases are configured
- Check parameter extraction logic
- Add context-based parameter resolution

### "API execution failed"
- Verify the API endpoint is accessible
- Check authentication token
- Review API endpoint configuration

### "Response formatting issues"
- Check LLM service configuration
- Verify LLM is running (vLLM/Ollama)
- Review formatting prompts
- Use fallback simple formatting

## License

Part of the Kyria Lab Backend project.
