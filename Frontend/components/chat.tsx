'use client';

import { useEffect, useState, useCallback } from 'react';
import { useSWRConfig } from 'swr';
import { ChatHeader } from '@/components/chat-header';
import { Artifact } from './artifact';
import { MultimodalInput } from './multimodal-input';
import { Messages } from './messages';
import type { VisibilityType } from './visibility-selector';
import { useArtifactSelector } from '@/hooks/use-artifact';
import { unstable_serialize } from 'swr/infinite';
import { getChatHistoryPaginationKey } from './sidebar-history';
import { toast } from './toast';
import { useSearchParams } from 'next/navigation';
import { useChatVisibility } from '@/hooks/use-chat-visibility';
import { useWebSocket } from '@/hooks/use-websocket';
import type { Attachment, ChatMessage } from '@/lib/types';
import type { UseChatHelpers } from '@ai-sdk/react';

export function Chat({
  id,
  initialMessages,
  initialChatModel,
  initialVisibilityType,
  isReadonly,
  autoResume,
}: {
  id: string;
  initialMessages: ChatMessage[];
  initialChatModel: string;
  initialVisibilityType: VisibilityType;
  isReadonly: boolean;
  autoResume: boolean;
}) {
  const { visibilityType } = useChatVisibility({
    chatId: id,
    initialVisibilityType,
  });

  const { mutate } = useSWRConfig();
  const [input, setInput] = useState<string>('');
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);

  // WebSocket integration
  const {
    sendMessage: wsSendMessage,
    isConnected,
    isTyping,
  } = useWebSocket({
    conversationId: id,
    onMessage: (message) => {
      // Handle incoming messages from WebSocket
      setMessages((prev) => {
        const exists = prev.find((m) => m.id === message.id);
        if (exists) {
          // Update existing message (for streaming chunks)
          return prev.map((m) =>
            m.id === message.id
              ? {
                ...m,
                parts: [{ type: 'text' as const, text: message.content }],
              }
              : m,
          );
        }
        // Add new message
        return [
          ...prev,
          {
            id: message.id,
            role: message.role,
            parts: [{ type: 'text' as const, text: message.content }],
            metadata: {
              createdAt: message.created_at || new Date().toISOString(),
            },
          },
        ];
      });
    },
    onError: (error) => {
      toast({
        type: 'error',
        description: error,
      });
    },
  });


  // Adapt sendMessage to be compatible with existing components
  const sendMessage = useCallback(
    async (message: any) => {
      // Extract text content from parts
      const textContent = message.parts
        ?.filter((part: any) => part.type === 'text')
        .map((part: any) => part.text)
        .join('\n') || '';

      // Send via WebSocket (it will handle adding the message optimistically)
      wsSendMessage(textContent);

      // Refresh chat history
      mutate(unstable_serialize(getChatHistoryPaginationKey));
    },
    [wsSendMessage, mutate],
  );

  // Create status that's compatible with existing components
  const status: UseChatHelpers<ChatMessage>['status'] = isTyping
    ? 'submitted'
    : 'ready';

  // Stop function (WebSocket doesn't support stopping mid-stream yet)
  const stop = useCallback(async () => {
    // TODO: Implement stop functionality for WebSocket
    console.warn('Stop functionality not yet implemented for WebSocket');
  }, []);

  // Regenerate function
  const regenerate = useCallback(async () => {
    // Remove last assistant message and resend last user message
    const lastUserMessage = [...messages]
      .reverse()
      .find((m) => m.role === 'user');
    if (lastUserMessage) {
      await sendMessage(lastUserMessage);
    }
  }, [messages, sendMessage]);

  const searchParams = useSearchParams();
  const query = searchParams.get('query');
  const [hasAppendedQuery, setHasAppendedQuery] = useState(false);

  useEffect(() => {
    if (query && !hasAppendedQuery && isConnected) {
      sendMessage({
        id: crypto.randomUUID(),
        role: 'user' as const,
        parts: [{ type: 'text', text: query }],
      });

      setHasAppendedQuery(true);
      window.history.replaceState({}, '', `/chat/${id}`);
    }
  }, [query, sendMessage, hasAppendedQuery, id, isConnected]);

  const [attachments, setAttachments] = useState<Array<Attachment>>([]);
  const isArtifactVisible = useArtifactSelector((state) => state.isVisible);

  return (
    <>
      <div className="flex flex-col min-w-0 h-dvh bg-background">
        <ChatHeader
          chatId={id}
          selectedModelId={initialChatModel}
          selectedVisibilityType={initialVisibilityType}
          isReadonly={isReadonly}
        />

        <Messages
          chatId={id}
          status={status}
          messages={messages}
          setMessages={setMessages}
          regenerate={regenerate}
          votes={undefined}
          isReadonly={isReadonly}
          isArtifactVisible={isArtifactVisible}
        />

        <form className="flex mx-auto px-4 bg-background pb-4 md:pb-6 gap-2 w-full md:max-w-3xl">
          {!isReadonly && (
            <MultimodalInput
              chatId={id}
              input={input}
              setInput={setInput}
              status={status}
              stop={stop}
              attachments={attachments}
              setAttachments={setAttachments}
              messages={messages}
              setMessages={setMessages}
              sendMessage={sendMessage}
              selectedVisibilityType={visibilityType}
            />
          )}
        </form>
      </div>

      <Artifact
        chatId={id}
        input={input}
        setInput={setInput}
        status={status}
        stop={stop}
        attachments={attachments}
        setAttachments={setAttachments}
        messages={messages}
        setMessages={setMessages}
        votes={undefined}
        sendMessage={sendMessage}
        regenerate={regenerate}
        isReadonly={isReadonly}
        selectedVisibilityType={visibilityType}
      />
    </>
  );
}
