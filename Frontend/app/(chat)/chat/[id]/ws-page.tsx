/**
 * WebSocket Chat Page
 * 
 * This is an alternative chat page that uses WebSocket for real-time communication
 * instead of HTTP streaming. To use this page, rename it to `page.tsx` and rename
 * the existing `page.tsx` to `page-http.tsx`.
 */

import { WebSocketChat } from '@/components/websocket-chat';
import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';

export default async function WebSocketChatPage({
    params,
}: {
    params: { id: string };
}) {
    const cookieStore = await cookies();
    const accessToken = cookieStore.get('access_token');

    if (!accessToken) {
        redirect('/login');
    }

    const conversationId = params.id;

    return (
        <div className="h-screen">
            <WebSocketChat
                conversationId={conversationId}
                initialMessages={[]}
            />
        </div>
    );
}

