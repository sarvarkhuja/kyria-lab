"""
WebSocket Client Test for Natural Language Query System
Demonstrates how to connect and send queries via WebSocket
"""
import asyncio
import json
import websockets
import sys


async def test_websocket_queries():
    """Test natural language queries via WebSocket"""

    # WebSocket connection URL
    # Note: You need to provide a valid JWT token
    # Get token by logging in first via /api/v1/auth/login
    token = input("Enter your JWT access token (or press Enter to use a test token): ").strip()

    if not token:
        print("⚠️  No token provided. Using dummy token (will likely fail authentication)")
        token = "test_token"

    ws_url = f"ws://localhost:8000/api/v1/ws/chat?token={token}"

    print(f"\n🔌 Connecting to WebSocket: {ws_url}\n")

    try:
        async with websockets.connect(ws_url) as websocket:
            print("✅ Connected to WebSocket!")

            # Receive welcome message
            welcome = await websocket.recv()
            print(f"📨 Received: {welcome}\n")

            # Test queries
            test_queries = [
                "Get me the latest invoices",
                "Show all paid invoices",
                "List invoices for client Acme Corp",
                "Find 5 recent invoices",
            ]

            for query in test_queries:
                print(f"\n{'='*80}")
                print(f"📤 Sending Query: {query}")
                print(f"{'='*80}")

                # Send query message
                message = {
                    "type": "query",
                    "data": {
                        "query": query,
                        "session_id": "test-session-123",
                        "context": {}
                    }
                }

                await websocket.send(json.dumps(message))
                print("✅ Query sent, waiting for response...")

                # Wait for response
                while True:
                    response_raw = await websocket.recv()
                    response = json.loads(response_raw)

                    msg_type = response.get("type")
                    msg_data = response.get("data", {})

                    print(f"\n📨 Received [{msg_type}]:")

                    if msg_type == "query_processing":
                        print(f"   ⏳ Processing query: {msg_data.get('query')}")

                    elif msg_type == "query":
                        print(f"   Intent: {msg_data.get('intent')}")
                        print(f"   Response: {msg_data.get('formatted_response')}")
                        print(f"   Processing Time: {msg_data.get('processing_time_ms', 0):.2f}ms")

                        if msg_data.get('data'):
                            print(f"\n   📊 Data:")
                            data = msg_data.get('data')
                            if isinstance(data, dict) and 'invoices' in data:
                                print(f"      Total: {data.get('total', 0)}")
                                invoices = data.get('invoices', [])[:3]  # Show first 3
                                for i, inv in enumerate(invoices, 1):
                                    print(f"      {i}. Invoice #{inv.get('invoice_number')} - "
                                          f"{inv.get('client_name')} - "
                                          f"${inv.get('amount', 0):.2f}")
                        break  # Query complete

                    elif msg_type == "error":
                        print(f"   ❌ Error: {msg_data.get('error')}")
                        print(f"   Code: {msg_data.get('code')}")
                        break

                    elif msg_type == "system":
                        print(f"   ℹ️  {msg_data.get('message')}")

                await asyncio.sleep(1)  # Small delay between queries

            print(f"\n\n{'='*80}")
            print("✅ All test queries completed!")
            print(f"{'='*80}\n")

    except websockets.exceptions.InvalidStatusCode as e:
        print(f"❌ Connection failed with status {e.status_code}")
        print("   Possible reasons:")
        print("   - Invalid or expired JWT token")
        print("   - Server not running")
        print("   - Authentication required")
        print("\n💡 Tip: Get a valid token by:")
        print("   1. Register/Login via POST /api/v1/auth/login")
        print("   2. Use the 'access_token' from the response")

    except ConnectionRefusedError:
        print("❌ Connection refused. Is the server running on localhost:8000?")

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Main entry point"""
    print("\n" + "="*80)
    print("WEBSOCKET NATURAL LANGUAGE QUERY CLIENT - TEST")
    print("="*80)
    print("\nThis script demonstrates how to send natural language queries")
    print("to the backend via WebSocket.")
    print("\nRequired:")
    print("  - Backend server running on localhost:8000")
    print("  - Valid JWT access token (from login)")
    print("  - User account in the database")
    print()

    try:
        asyncio.run(test_websocket_queries())
    except KeyboardInterrupt:
        print("\n\n👋 Test interrupted by user")


if __name__ == "__main__":
    main()
