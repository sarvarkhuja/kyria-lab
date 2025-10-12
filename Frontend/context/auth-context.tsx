'use client';

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { apiClient } from '@/lib/api-client';

interface User {
    id: string;
    email: string;
    username: string;
    full_name?: string;
}

interface AuthContextType {
    user: User | null;
    loading: boolean;
    login: (email: string, password: string) => Promise<void>;
    register: (username: string, email: string, password: string, full_name?: string) => Promise<void>;
    logout: () => Promise<void>;
    refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState(true);

    const refreshUser = useCallback(async () => {
        const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;

        if (!token) {
            setUser(null);
            setLoading(false);
            return;
        }

        try {
            const userData = await apiClient.getCurrentUser();
            setUser(userData as User);
        } catch (error) {
            console.error('Failed to fetch user:', error);
            localStorage.removeItem('access_token');
            localStorage.removeItem('refresh_token');
            setUser(null);
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        refreshUser();
    }, [refreshUser]);

    const login = async (email: string, password: string) => {
        try {
            await apiClient.login(email, password);
            await refreshUser();
            // Navigation is handled by the calling component
        } catch (error) {
            throw error;
        }
    };

    const register = async (username: string, email: string, password: string, full_name?: string) => {
        try {
            await apiClient.register({ username, email, password, full_name });
            // Auto-login after registration
            await apiClient.login(email, password);
            await refreshUser();
            // Navigation is handled by the calling component
        } catch (error) {
            throw error;
        }
    };

    const logout = async () => {
        try {
            await apiClient.logout();
        } catch (error) {
            console.error('Logout error:', error);
        } finally {
            setUser(null);
            // Redirect to login - use window.location for a full page reload to clear state
            if (typeof window !== 'undefined') {
                window.location.href = '/login';
            }
        }
    };

    return (
        <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
}

