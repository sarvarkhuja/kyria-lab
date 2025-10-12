#!/usr/bin/env python3
"""
Test script for Natural Language Query System
Tests the complete flow through WebSocket with automatic query detection
"""
import asyncio
import websockets
import json
import sys
from typing import Dict, Any

# Configuration
WS_URL = "ws://localhost:8000/api/v1/ws/chat"
ACCESS_TOKEN = None  # Will be set from command line argument

# Test queries
TEST_QUERIES = [
    "Get me the latest invoices",
    "Show invoice 1",
    "List all paid invoices",
    "Find invoices for client Acme",
    "Show me 5 recent invoices",
]


class Colors:
    """Terminal colors for pretty output"""
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'


def print_header(text: str):
    """Print a colored header"""
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.HEADER}{text}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.HEADER}{'='*60}{Colors.END}\n")


def print_success(text: str):
    """Print success message"""
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")


def print_error(text: str):
    """Print error message"""
    print(f"{Colors.RED}✗ {text}{Colors.END}")


def print_info(text: str):
    """Print info message"""
    print(f"{Colors.CYAN}ℹ {text}{Colors.END}")


def print_warning(text: str):
    """Print warning message"""
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")


async def test_websocket_connection():
    """Test WebSocket connection"""
    print_header("Testing WebSocket Connection")
    
    try:
        url = f"{WS_URL}?token={ACCESS_TOKEN}"
        print_info(f"Connecting to: {WS_URL}")
        
        async with websockets.connect(url) as websocket:
            print_success("Connected to WebSocket!")
            
            # Wait for welcome message
            response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            data = json.loads(response)
            
            if data.get("type") == "system":
                print_success(f"Received welcome: {data['data']['message']}")
            
            return websocket
            
    except asyncio.TimeoutError:
        print_error("Connection timeout")
        return None
    except Exception as e:
        print_error(f"Connection failed: {e}")
        return None


async def send_query(websocket, query: str, conversation_id: str = "test-conv-001"):
    """Send a query through WebSocket and receive response"""
    print_header(f"Testing Query: {query}")
    
    try:
        # Send query as a chat message (automatic detection will route it)
        message = {
            "type": "chat",
            "data": {
                "conversation_id": conversation_id,
                "content": query
            }
        }
        
        print_info(f"Sending message...")
        await websocket.send(json.dumps(message))
        print_success("Message sent")
        
        # Receive responses
        query_detected = False
        query_response = None
        timeout = 30  # 30 seconds timeout
        
        print_info("Waiting for responses...")
        
        try:
            while True:
                response = await asyncio.wait_for(websocket.recv(), timeout=timeout)
                data = json.loads(response)
                
                msg_type = data.get("type")
                msg_data = data.get("data", {})
                
                print(f"\n{Colors.CYAN}Received: {msg_type}{Colors.END}")
                
                if msg_type == "query_processing":
                    query_detected = True
                    print_success("Query detected by backend!")
                    print_info(f"Processing query: {msg_data.get('query')}")
                
                elif msg_type == "query":
                    query_response = msg_data
                    print_success("Query response received!")
                    print(f"\n{Colors.BOLD}Intent:{Colors.END} {msg_data.get('intent')}")
                    print(f"{Colors.BOLD}Response:{Colors.END}\n{msg_data.get('formatted_response')}\n")
                    
                    if msg_data.get('metadata'):
                        meta = msg_data['metadata']
                        print(f"{Colors.BOLD}Metadata:{Colors.END}")
                        print(f"  - Confidence: {meta.get('confidence', 0):.2%}")
                        print(f"  - Endpoint: {meta.get('endpoint')}")
                        print(f"  - Execution Time: {meta.get('execution_time_ms', 0):.1f}ms")
                        print(f"  - Total Processing Time: {msg_data.get('processing_time_ms', 0):.1f}ms")
                    
                    # Show raw data if available
                    if msg_data.get('data'):
                        print(f"\n{Colors.BOLD}Raw Data:{Colors.END}")
                        print(json.dumps(msg_data['data'], indent=2)[:500])  # First 500 chars
                    
                    break  # Query complete
                
                elif msg_type == "response_start":
                    print_warning("Regular chat response started (query not detected)")
                    return False
                
                elif msg_type == "error":
                    print_error(f"Error: {msg_data.get('error')}")
                    print_error(f"Code: {msg_data.get('code')}")
                    return False
                
                elif msg_type == "chat":
                    # User message echo
                    print_info(f"Message saved: {msg_data.get('content')}")
        
        except asyncio.TimeoutError:
            print_error(f"Timeout waiting for response (waited {timeout}s)")
            return False
        
        if query_detected and query_response:
            print_success("✓ Query processed successfully through NL Query System!")
            return True
        else:
            print_warning("Query was processed but not through NL Query System")
            return False
            
    except Exception as e:
        print_error(f"Error during query test: {e}")
        import traceback
        print(traceback.format_exc())
        return False


async def run_tests():
    """Run all tests"""
    print_header("Natural Language Query System - End-to-End Test")
    
    if not ACCESS_TOKEN:
        print_error("No access token provided!")
        print_info("Usage: python test_nl_query_system.py <ACCESS_TOKEN>")
        print_info("\nTo get an access token:")
        print_info("1. Start the backend server")
        print_info("2. Login via POST /api/v1/auth/login")
        print_info("3. Use the 'access_token' from the response")
        return False
    
    # Test connection
    url = f"{WS_URL}?token={ACCESS_TOKEN}"
    
    try:
        print_info(f"Connecting to: {WS_URL}")
        
        async with websockets.connect(url) as websocket:
            print_success("Connected to WebSocket!")
            
            # Wait for welcome message
            response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            data = json.loads(response)
            
            if data.get("type") == "system":
                print_success(f"Welcome: {data['data']['message']}")
            
            # Run query tests
            results = []
            for query in TEST_QUERIES:
                result = await send_query(websocket, query)
                results.append((query, result))
                await asyncio.sleep(1)  # Small delay between tests
            
            # Print summary
            print_header("Test Summary")
            passed = sum(1 for _, r in results if r)
            total = len(results)
            
            print(f"\n{Colors.BOLD}Results: {passed}/{total} tests passed{Colors.END}\n")
            
            for query, result in results:
                if result:
                    print_success(f"{query}")
                else:
                    print_error(f"{query}")
            
            if passed == total:
                print(f"\n{Colors.GREEN}{Colors.BOLD}🎉 All tests passed!{Colors.END}\n")
                return True
            else:
                print(f"\n{Colors.YELLOW}{Colors.BOLD}⚠ Some tests failed{Colors.END}\n")
                return False
                
    except websockets.exceptions.InvalidStatusCode as e:
        print_error(f"WebSocket connection failed: {e}")
        print_warning("Make sure:")
        print_warning("1. Backend server is running")
        print_warning("2. Access token is valid")
        print_warning("3. WebSocket endpoint is accessible")
        return False
        
    except Exception as e:
        print_error(f"Test failed: {e}")
        import traceback
        print(traceback.format_exc())
        return False


def main():
    """Main entry point"""
    global ACCESS_TOKEN
    
    if len(sys.argv) < 2:
        print_error("Missing access token!")
        print_info("Usage: python test_nl_query_system.py <ACCESS_TOKEN>")
        print_info("\nTo get an access token:")
        print_info("1. Start the backend server: cd Backend && python -m uvicorn app.main:app --reload")
        print_info("2. Login via API:")
        print_info("   curl -X POST http://localhost:8000/api/v1/auth/login \\")
        print_info("        -H 'Content-Type: application/json' \\")
        print_info("        -d '{\"username\":\"your_username\",\"password\":\"your_password\"}'")
        print_info("3. Copy the 'access_token' from the response")
        print_info("4. Run: python test_nl_query_system.py <access_token>")
        sys.exit(1)
    
    ACCESS_TOKEN = sys.argv[1]
    
    success = asyncio.run(run_tests())
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

