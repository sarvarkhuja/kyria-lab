'use client';

import { useWebSocket, type Message } from '@/hooks/use-websocket';
import { useState, useEffect, useRef } from 'react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { toast } from '@/components/toast';

interface WebSocketChatProps {
    conversationId: string;
    initialMessages?: Message[];
}

export function WebSocketChat({ conversationId, initialMessages = [] }: WebSocketChatProps) {
    const [input, setInput] = useState('');
    const [displayMessages, setDisplayMessages] = useState(initialMessages);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const { messages, sendMessage, isConnected, isTyping } = useWebSocket({
        conversationId,
        onMessage: (message) => {
            console.log('Message received:', message);
        },
        onError: (error) => {
            toast({
                type: 'error',
                description: error,
            });
        },
    });

    // Merge WebSocket messages with display messages
    useEffect(() => {
        if (messages.length > 0) {
            setDisplayMessages((prev) => {
                // Create a map of existing message IDs
                const existingIds = new Set(prev.map((m) => m.id));

                // Add new messages that don't exist
                const newMessages = messages.filter((m) => !existingIds.has(m.id));

                // Update existing assistant messages with new content
                const updated = prev.map((msg) => {
                    if (msg.role === 'assistant') {
                        const wsMsg = messages.find((m) => m.id === msg.id);
                        if (wsMsg && wsMsg.content !== msg.content) {
                            return wsMsg;
                        }
                    }
                    return msg;
                });

                return [...updated, ...newMessages];
            });
        }
    }, [messages]);

    // Auto-scroll to bottom
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [displayMessages]);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim() || !isConnected) return;

        sendMessage(input);
        setInput('');
    };

    const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit(e);
        }
    };

    return (
        <div className="flex flex-col h-full">
            {/* Connection Status */}
            <div className="px-4 py-2 bg-muted border-b">
                <div className="flex items-center gap-2">
                    <div
                        className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}
                    />
                    <span className="text-sm">
                        {isConnected ? 'Connected' : 'Disconnected'}
                    </span>
                    {isTyping && (
                        <span className="text-sm text-muted-foreground ml-2">AI is typing...</span>
                    )}
                </div>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4">
                {displayMessages.length === 0 && (
                    <div className="text-center text-muted-foreground py-8">
                        No messages yet. Start a conversation!
                    </div>
                )}

                {displayMessages.map((message) => {
                    const isQueryResponse = message.metadata?.type === 'query_response';

                    return (
                        <div
                            key={message.id}
                            className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                        >
                            <div
                                className={`max-w-[80%] rounded-lg px-4 py-2 ${message.role === 'user'
                                    ? 'bg-primary text-primary-foreground'
                                    : isQueryResponse
                                        ? 'bg-blue-50 dark:bg-blue-950 border border-blue-200 dark:border-blue-800'
                                        : 'bg-muted'
                                    }`}
                            >
                                <div className="text-xs font-semibold mb-1 opacity-70 flex items-center gap-2">
                                    {message.role === 'user' ? 'You' : 'Assistant'}
                                    {isQueryResponse && message.metadata && (
                                        <span className="text-xs bg-blue-500 text-white px-2 py-0.5 rounded">
                                            Query: {message.metadata.intent}
                                        </span>
                                    )}
                                </div>
                                <div className="whitespace-pre-wrap">{message.content}</div>

                                {/* Display query metadata */}
                                {isQueryResponse && message.metadata?.metadata && (
                                    <div className="mt-2 pt-2 border-t border-blue-200 dark:border-blue-800 text-xs opacity-70">
                                        <div className="flex gap-4">
                                            {message.metadata.metadata.confidence && (
                                                <span>
                                                    Confidence: {(message.metadata.metadata.confidence * 100).toFixed(0)}%
                                                </span>
                                            )}
                                            {message.metadata.processing_time_ms && (
                                                <span>
                                                    Time: {message.metadata.processing_time_ms.toFixed(0)}ms
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                )}
                            </div>
                        </div>
                    );
                })}

                <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <form onSubmit={handleSubmit} className="border-t p-4">
                <div className="flex gap-2">
                    <Textarea
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder={
                            isConnected ? 'Type a message...' : 'Connecting...'
                        }
                        disabled={!isConnected || isTyping}
                        className="resize-none"
                        rows={3}
                    />
                    <Button
                        type="submit"
                        disabled={!isConnected || !input.trim() || isTyping}
                        className="px-6"
                    >
                        Send
                    </Button>
                </div>
                <div className="text-xs text-muted-foreground mt-2">
                    Press Enter to send, Shift+Enter for new line
                </div>
            </form>
        </div>
    );
}

