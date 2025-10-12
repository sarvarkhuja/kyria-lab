'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { Chat } from '@/components/chat';
import { DataStreamHandler } from '@/components/data-stream-handler';
import { DEFAULT_CHAT_MODEL } from '@/lib/ai/models';
import { apiClient } from '@/lib/api-client';
import type { ChatMessage } from '@/lib/types';

export default function Page() {
  const params = useParams();
  const router = useRouter();
  const id = params.id as string;

  const [isLoading, setIsLoading] = useState(true);
  const [conversation, setConversation] = useState<any>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        setIsLoading(true);
        setError(null);

        // Fetch conversation from backend
        const conversationData = await apiClient.getConversation(id);
        setConversation(conversationData);

        // Fetch messages from backend
        const messagesData = await apiClient.getMessages(id);

        // Convert backend messages to UI format
        const uiMessages: ChatMessage[] = (messagesData as any[]).map((msg: any) => ({
          id: msg.id,
          role: msg.role as 'user' | 'assistant' | 'system',
          parts: [{ type: 'text' as const, text: msg.content }],
          metadata: {
            createdAt: msg.created_at,
          },
        }));

        setMessages(uiMessages);
      } catch (error) {
        console.error('Error fetching conversation:', error);
        setError(error instanceof Error ? error.message : 'Failed to load conversation');
        // If conversation not found, redirect to home
        router.push('/');
      } finally {
        setIsLoading(false);
      }
    }

    if (id) {
      fetchData();
    }
  }, [id, router]);

  if (isLoading) {
    return (
      <div className="flex h-dvh w-screen items-center justify-center bg-background">
        <div className="text-sm text-gray-500">Loading conversation...</div>
      </div>
    );
  }

  if (error || !conversation) {
    return (
      <div className="flex h-dvh w-screen items-center justify-center bg-background">
        <div className="text-sm text-red-500">{error || 'Conversation not found'}</div>
      </div>
    );
  }

  return (
    <>
      <Chat
        id={conversation.id}
        initialMessages={messages}
        initialChatModel={DEFAULT_CHAT_MODEL}
        initialVisibilityType={conversation.visibility || 'private'}
        isReadonly={false}
        autoResume={true}
      />
      <DataStreamHandler />
    </>
  );
}
