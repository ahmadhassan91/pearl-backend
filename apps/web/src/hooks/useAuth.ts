import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface User {
    id: number;
    email: string;
    fullName?: string;
    role: 'admin' | 'coordinator';
}

interface AuthState {
    token: string | null;
    user: User | null;
    isAuthenticated: boolean;
    login: (token: string, user: User) => void;
    logout: () => void;
}

// Simple auth hook using local state (for PoC)
// In production, use zustand/persist or similar

let authState: AuthState = {
    token: localStorage.getItem('cite_token'),
    user: JSON.parse(localStorage.getItem('cite_user') || 'null'),
    isAuthenticated: !!localStorage.getItem('cite_token'),
    login: () => { },
    logout: () => { },
};

const listeners = new Set<() => void>();

function notifyListeners() {
    listeners.forEach(listener => listener());
}

export function useAuth() {
    const [, forceUpdate] = React.useState({});

    React.useEffect(() => {
        const listener = () => forceUpdate({});
        listeners.add(listener);
        return () => { listeners.delete(listener); };
    }, []);

    return {
        token: authState.token,
        user: authState.user,
        isAuthenticated: authState.isAuthenticated,
        login: (token: string, user: User) => {
            authState = {
                ...authState,
                token,
                user,
                isAuthenticated: true,
            };
            localStorage.setItem('cite_token', token);
            localStorage.setItem('cite_user', JSON.stringify(user));
            notifyListeners();
        },
        logout: () => {
            authState = {
                ...authState,
                token: null,
                user: null,
                isAuthenticated: false,
            };
            localStorage.removeItem('cite_token');
            localStorage.removeItem('cite_user');
            notifyListeners();
        },
    };
}

import React from 'react';
