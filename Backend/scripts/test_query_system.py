"""
Test script for the Natural Language Query System
Demonstrates how to use the query orchestrator
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.query_orchestrator import query_orchestrator
from app.services.api_registry import api_registry
from app.utils.logger import logger


async def test_query(query: str, context: dict = None):
    """Test a single query"""
    print(f"\n{'='*80}")
    print(f"QUERY: {query}")
    print(f"{'='*80}")

    result = await query_orchestrator.process_query(
        query=query,
        context=context,
        auth_token=None  # For testing, we'll skip auth
    )

    print(f"\n📋 Classification:")
    print(f"   Intent: {result.classification.intent}")
    print(f"   Endpoint: {result.classification.endpoint_id}")
    print(f"   Confidence: {result.classification.confidence:.2%}")
    print(f"   Parameters: {result.classification.parameters}")

    if result.classification.missing_parameters:
        print(f"   Missing: {result.classification.missing_parameters}")

    print(f"\n⚙️  Execution:")
    if result.execution:
        print(f"   Success: {result.execution.success}")
        print(f"   Status: {result.execution.status_code}")
        if result.execution.success and result.execution.data:
            print(f"   Data Preview: {str(result.execution.data)[:200]}...")
        if result.execution.error:
            print(f"   Error: {result.execution.error}")
    else:
        print("   Not executed (missing parameters or low confidence)")

    print(f"\n💬 Formatted Response:")
    print(f"   {result.formatted_response}")

    print(f"\n📊 Metadata:")
    for key, value in result.metadata.items():
        print(f"   {key}: {value}")

    print(f"\n⏱️  Processing Time: {result.processing_time_ms:.2f}ms")


async def main():
    """Run test queries"""

    print("\n" + "="*80)
    print("NATURAL LANGUAGE QUERY SYSTEM - TEST SUITE")
    print("="*80)

    # Display available endpoints
    print("\n📚 Available API Endpoints:")
    endpoints = api_registry.get_all_endpoints()
    for endpoint in endpoints:
        print(f"   • {endpoint.endpoint_id}: {endpoint.description}")
        print(f"     Intents: {', '.join(endpoint.intents[:3])}...")
        print()

    # Test queries
    test_queries = [
        "Get me the latest invoices",
        "Show all invoices",
        "List invoices for client Acme Corp",
        "Find paid invoices",
        "Get 5 recent invoices",
        "Show invoice 123",
        "List draft invoices",
        "Get invoices with status sent",
    ]

    print("\n" + "="*80)
    print("RUNNING TEST QUERIES")
    print("="*80)

    for query in test_queries:
        try:
            await test_query(query)
            await asyncio.sleep(0.5)  # Small delay between queries
        except Exception as e:
            print(f"\n❌ Error processing query '{query}': {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*80)
    print("TEST SUITE COMPLETE")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
