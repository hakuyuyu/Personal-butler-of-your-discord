'use client';

import { useState, useEffect } from 'react';
import api from '../lib/api';

export default function Dashboard() {
    const [config, setConfig] = useState<any>({});
    const [status, setStatus] = useState<string>('unknown');
    const [loading, setLoading] = useState(false);
    const [message, setMessage] = useState('');

    useEffect(() => {
        fetchConfig();
        fetchStatus();
        const interval = setInterval(fetchStatus, 5000);
        return () => clearInterval(interval);
    }, []);

    const fetchConfig = async () => {
        try {
            const { data } = await api.get('/config/');
            setConfig(data);
        } catch (e) {
            console.error('Failed to fetch config', e);
        }
    };

    const fetchStatus = async () => {
        try {
            const { data } = await api.get('/workers/status');
            setStatus(data.status);
        } catch (e) {
            console.error('Failed to fetch status', e);
        }
    };

    const handleSave = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        try {
            const { data } = await api.post('/config/', config);
            setConfig(data);
            setMessage('Configuration saved!');
        } catch (e) {
            setMessage('Failed to save configuration');
        } finally {
            setLoading(false);
        }
    };

    const toggleWorker = async () => {
        setLoading(true);
        try {
            if (status === 'running') {
                await api.post('/workers/stop');
            } else {
                await api.post('/workers/start');
            }
            // Status update will happen via poll or manual fetch
            setTimeout(fetchStatus, 1000);
        } catch (e: any) {
            setMessage(`Action failed: ${e.response?.data?.detail || e.message}`);
        } finally {
            setLoading(false);
        }
    };

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const val = e.target.type === 'checkbox' ? e.target.checked : e.target.value;
        setConfig({ ...config, [e.target.name]: val });
    }

    return (
        <div className="max-w-4xl mx-auto p-6 bg-slate-800 rounded-xl shadow-lg">
            <div className="flex justify-between items-center mb-6">
                <h2 className="text-2xl font-bold">Dashboard</h2>
                <div className="flex items-center gap-4">
                    <span className={`px-3 py-1 rounded-full text-sm font-bold ${status === 'running' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                        }`}>
                        Status: {status.toUpperCase()}
                    </span>
                    <button
                        onClick={toggleWorker}
                        disabled={loading}
                        className={`px-4 py-2 rounded font-bold transition-colors ${status === 'running'
                                ? 'bg-red-600 hover:bg-red-700'
                                : 'bg-green-600 hover:bg-green-700'
                            }`}
                    >
                        {status === 'running' ? 'Stop Worker' : 'Start Worker'}
                    </button>
                </div>
            </div>

            {message && (
                <div className="mb-4 p-3 bg-blue-500/10 text-blue-400 rounded border border-blue-500/20">
                    {message}
                </div>
            )}

            <form onSubmit={handleSave} className="grid grid-cols-1 gap-6">
                <div className="space-y-4">
                    <h3 className="text-lg font-semibold text-slate-300 border-b border-slate-700 pb-2">Discord Configuration</h3>
                    <div>
                        <label className="block text-sm text-slate-400 mb-1">Discord User Token (Encrypted)</label>
                        <input
                            type="password"
                            name="discord_token"
                            value={config.discord_token || ''}
                            onChange={handleChange}
                            className="w-full bg-slate-900 border border-slate-700 rounded p-2 focus:border-blue-500 outline-none"
                            placeholder="Your Discord User Token"
                        />
                    </div>
                </div>

                <div className="space-y-4">
                    <h3 className="text-lg font-semibold text-slate-300 border-b border-slate-700 pb-2">Telegram Configuration (Regular)</h3>
                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm text-slate-400 mb-1">Bot Token</label>
                            <input
                                type="text"
                                name="telegram_regular_token"
                                value={config.telegram_regular_token || ''}
                                onChange={handleChange}
                                className="w-full bg-slate-900 border border-slate-700 rounded p-2 focus:border-blue-500 outline-none"
                            />
                        </div>
                        <div>
                            <label className="block text-sm text-slate-400 mb-1">Chat ID</label>
                            <input
                                type="text"
                                name="telegram_regular_chat_id"
                                value={config.telegram_regular_chat_id || ''}
                                onChange={handleChange}
                                className="w-full bg-slate-900 border border-slate-700 rounded p-2 focus:border-blue-500 outline-none"
                            />
                        </div>
                    </div>
                </div>

                <div className="space-y-4">
                    <h3 className="text-lg font-semibold text-slate-300 border-b border-slate-700 pb-2">Telegram Configuration (Premium)</h3>
                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm text-slate-400 mb-1">Bot Token</label>
                            <input
                                type="text"
                                name="telegram_premium_token"
                                value={config.telegram_premium_token || ''}
                                onChange={handleChange}
                                className="w-full bg-slate-900 border border-slate-700 rounded p-2 focus:border-blue-500 outline-none"
                            />
                        </div>
                        <div>
                            <label className="block text-sm text-slate-400 mb-1">Chat ID</label>
                            <input
                                type="text"
                                name="telegram_premium_chat_id"
                                value={config.telegram_premium_chat_id || ''}
                                onChange={handleChange}
                                className="w-full bg-slate-900 border border-slate-700 rounded p-2 focus:border-blue-500 outline-none"
                            />
                        </div>
                    </div>
                </div>

                <div className="space-y-4">
                    <h3 className="text-lg font-semibold text-slate-300 border-b border-slate-700 pb-2">Channels</h3>
                    <div>
                        <label className="block text-sm text-slate-400 mb-1">Alert Channel IDs (Comma separated)</label>
                        <input
                            type="text"
                            name="alert_channel_ids"
                            value={config.alert_channel_ids || ''}
                            onChange={handleChange}
                            className="w-full bg-slate-900 border border-slate-700 rounded p-2 focus:border-blue-500 outline-none"
                            placeholder="12345678, 87654321"
                        />
                    </div>
                    <div>
                        <label className="block text-sm text-slate-400 mb-1">Ticker Channel IDs</label>
                        <input
                            type="text"
                            name="ticker_channel_ids"
                            value={config.ticker_channel_ids || ''}
                            onChange={handleChange}
                            className="w-full bg-slate-900 border border-slate-700 rounded p-2 focus:border-blue-500 outline-none"
                        />
                    </div>
                    <div>
                        <label className="block text-sm text-slate-400 mb-1">Premium Tickers</label>
                        <input
                            type="text"
                            name="premium_tickers"
                            value={config.premium_tickers || ''}
                            onChange={handleChange}
                            className="w-full bg-slate-900 border border-slate-700 rounded p-2 focus:border-blue-500 outline-none"
                        />
                    </div>
                </div>

                <button
                    type="submit"
                    disabled={loading}
                    className="w-full py-3 bg-blue-600 rounded font-bold hover:bg-blue-700 transition-colors disabled:opacity-50"
                >
                    {loading ? 'Saving...' : 'Save Configuration'}
                </button>
            </form>
        </div>
    );
}
