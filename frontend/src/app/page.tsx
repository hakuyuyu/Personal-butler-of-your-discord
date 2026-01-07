'use client';

import { useEffect, useState } from 'react';
import Dashboard from '../components/Dashboard';

export default function Home() {
    const [isLoggedIn, setIsLoggedIn] = useState(false);

    useEffect(() => {
        const token = localStorage.getItem('token');
        setIsLoggedIn(!!token);
    }, []);

    const handleLogin = () => {
        window.location.href = 'http://localhost:8000/auth/discord/login';
    };

    return (
        <main className="min-h-screen p-8">
            <header className="mb-12 text-center">
                <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 text-transparent bg-clip-text mb-4">
                    Personal Butler of your Discord
                </h1>
                <p className="text-slate-400">Manage your Discord relays efficiently.</p>
            </header>

            {isLoggedIn ? (
                <Dashboard />
            ) : (
                <div className="flex justify-center">
                    <button
                        onClick={handleLogin}
                        className="px-8 py-4 bg-[#5865F2] hover:bg-[#4752C4] rounded-lg font-bold text-white text-lg transition-colors flex items-center gap-3 shadow-lg shadow-blue-500/20"
                    >
                        Connect with Discord
                    </button>
                </div>
            )}
        </main>
    );
}
