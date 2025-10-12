import { useEffect, useRef, useState, useCallback } from "react";

const WS_BASE_URL =
	process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/api/v1/ws/chat";

export interface Message {
	id: string;
	role: "user" | "assistant";
	content: string;
	created_at?: string;
	metadata?: {
		type?: string;
		intent?: string;
		data?: any;
		metadata?: any;
		processing_time_ms?: number;
		[key: string]: any;
	};
}

interface UseWebSocketOptions {
	conversationId: string;
	onMessage?: (message: Message) => void;
	onError?: (error: string) => void;
}

export function useWebSocket({
	conversationId,
	onMessage,
	onError,
}: UseWebSocketOptions) {
	const [messages, setMessages] = useState<Message[]>([]);
	const [isConnected, setIsConnected] = useState(false);
	const [isTyping, setIsTyping] = useState(false);
	const wsRef = useRef<WebSocket | null>(null);
	const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
	const shouldConnectRef = useRef<boolean>(false);

	const connect = useCallback(() => {
		const token = localStorage.getItem("access_token");
		if (!token) {
			console.error("No access token found");
			onError?.("No access token found");
			return;
		}

		// Don't reconnect if we haven't explicitly tried to connect yet
		if (!shouldConnectRef.current) {
			return;
		}

		try {
			// Build WebSocket URL - conversation ID is sent in message data, not URL
			const wsUrl = `${WS_BASE_URL}?token=${token}`;
			console.log("📡 Connecting to WebSocket:", wsUrl);

			if (!WS_BASE_URL) {
				throw new Error(
					"WebSocket URL is not configured. Please set NEXT_PUBLIC_WS_URL environment variable."
				);
			}

			const ws = new WebSocket(wsUrl);

			ws.onopen = () => {
				console.log("✅ WebSocket connected");
				setIsConnected(true);
			};

			ws.onmessage = (event) => {
				try {
					const data = JSON.parse(event.data);
					console.log("📩 WebSocket message:", data.type, data);

					switch (data.type) {
						case "system":
							console.log("System message:", data.data.message);
							break;

						case "chat":
							// User message confirmation
							if (data.data.role === "user") {
								const userMsg: Message = {
									id: data.data.message_id,
									role: "user",
									content: data.data.content,
									created_at: data.data.created_at,
								};
								onMessage?.(userMsg);
							}
							break;

						case "query_processing":
							// Query is being processed
							console.log("Query processing:", data.data.query);
							setIsTyping(true);
							break;

						case "query":
							// Query response received
							console.log("Query response:", data.data);
							setIsTyping(false);

							// Add query response as an assistant message
							const queryResponseMsg: Message = {
								id: `query-${Date.now()}`,
								role: "assistant",
								content: data.data.formatted_response,
								created_at: data.timestamp,
								metadata: {
									type: "query_response",
									intent: data.data.intent,
									data: data.data.data,
									metadata: data.data.metadata,
									processing_time_ms: data.data.processing_time_ms,
								},
							};

							setMessages((prev) => [...prev, queryResponseMsg]);
							onMessage?.(queryResponseMsg);
							break;

						case "response_start":
							setIsTyping(true);
							break;

						case "response_chunk":
							setMessages((prev) => {
								const lastMsg = prev[prev.length - 1];
								if (
									lastMsg?.role === "assistant" &&
									lastMsg.id === data.data.message_id
								) {
									// Append to existing message
									const updatedMsg = {
										...lastMsg,
										content: lastMsg.content + data.data.content,
									};
									// Notify parent component about the update
									onMessage?.(updatedMsg);
									return [...prev.slice(0, -1), updatedMsg];
								}
								// Create new assistant message
								const newMsg: Message = {
									id: data.data.message_id,
									role: "assistant",
									content: data.data.content,
								};
								onMessage?.(newMsg);
								return [...prev, newMsg];
							});
							break;

						case "response_end":
							setIsTyping(false);
							break;

						case "error":
							console.error("WebSocket error:", data.data);
							const errorMsg = data.data.error || "An error occurred";
							onError?.(errorMsg);
							setIsTyping(false);
							break;

						case "status":
							console.log("Status:", data.data.message);
							break;

						default:
							console.warn("Unknown message type:", data.type);
					}
				} catch (error) {
					console.error("Error parsing WebSocket message:", error);
				}
			};

			ws.onerror = (error) => {
				console.error("WebSocket error occurred:", {
					error,
					readyState: ws.readyState,
					url: ws.url,
					type: error.type,
					target: error.target,
				});
				setIsConnected(false);
				onError?.("WebSocket connection error");
			};

			ws.onclose = () => {
				console.log("🔌 WebSocket disconnected");
				setIsConnected(false);

				// Clear existing timeout
				if (reconnectTimeoutRef.current) {
					clearTimeout(reconnectTimeoutRef.current);
				}

				// Only reconnect if we're supposed to be connected
				if (shouldConnectRef.current) {
					reconnectTimeoutRef.current = setTimeout(() => {
						console.log("Attempting to reconnect...");
						connect();
					}, 3000);
				}
			};

			wsRef.current = ws;
		} catch (error) {
			console.error("Error creating WebSocket:", {
				error,
				message: error instanceof Error ? error.message : String(error),
				wsUrl: `${WS_BASE_URL}?token=${token?.substring(0, 20)}...`,
			});
			onError?.(
				error instanceof Error
					? error.message
					: "Failed to create WebSocket connection"
			);
		}
	}, [conversationId, onMessage, onError]);

	// Cleanup on unmount
	useEffect(() => {
		return () => {
			shouldConnectRef.current = false;
			if (reconnectTimeoutRef.current) {
				clearTimeout(reconnectTimeoutRef.current);
			}
			if (wsRef.current) {
				wsRef.current.close();
			}
		};
	}, []);

	const sendMessage = useCallback(
		(content: string) => {
			// Initialize connection on first message if not already connected
			if (!shouldConnectRef.current) {
				console.log("🚀 Initializing WebSocket connection on first message");
				shouldConnectRef.current = true;
				connect();
			}

			// Wait for connection if not open yet
			if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
				// Queue the message to be sent when connection is established
				const checkConnection = setInterval(() => {
					if (wsRef.current?.readyState === WebSocket.OPEN) {
						clearInterval(checkConnection);
						sendMessageInternal(content);
					}
				}, 100);

				// Timeout after 5 seconds
				setTimeout(() => {
					clearInterval(checkConnection);
					if (wsRef.current?.readyState !== WebSocket.OPEN) {
						console.error("WebSocket connection timeout");
						onError?.("Failed to connect to chat server");
					}
				}, 5000);
				return;
			}

			sendMessageInternal(content);
		},
		[conversationId, onError, connect]
	);

	const sendMessageInternal = (content: string) => {
		try {
			wsRef.current?.send(
				JSON.stringify({
					type: "chat",
					data: {
						conversation_id: conversationId,
						content: content,
					},
				})
			);
		} catch (error) {
			console.error("Error sending message:", error);
			onError?.("Failed to send message");
		}
	};

	const disconnect = useCallback(() => {
		shouldConnectRef.current = false;
		if (reconnectTimeoutRef.current) {
			clearTimeout(reconnectTimeoutRef.current);
		}
		if (wsRef.current) {
			wsRef.current.close();
		}
	}, []);

	return {
		messages,
		sendMessage,
		isConnected,
		isTyping,
		disconnect,
		clearMessages: () => setMessages([]),
	};
}
