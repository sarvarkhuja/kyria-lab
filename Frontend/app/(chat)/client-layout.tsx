'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/context/auth-context';
import { AppSidebar } from '@/components/app-sidebar';
import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar';
import { DataStreamProvider } from '@/components/data-stream-provider';

export function ClientLayout({
    children,
    isCollapsed,
}: {
    children: React.ReactNode;
    isCollapsed: boolean;
}) {
    const { user, loading } = useAuth();
    const router = useRouter();

    useEffect(() => {
        if (!loading && !user) {
            router.replace('/login');
        }
    }, [user, loading, router]);

    if (loading) {
        return (
            <div className="flex h-dvh w-screen items-center justify-center bg-background">
                <div className="text-sm text-gray-500">Loading...</div>
            </div>
        );
    }

    if (!user) {
        return null;
    }

    return (
        <DataStreamProvider>
            <SidebarProvider defaultOpen={!isCollapsed}>
                <AppSidebar />
                <SidebarInset>{children}</SidebarInset>
            </SidebarProvider>
        </DataStreamProvider>
    );
}

