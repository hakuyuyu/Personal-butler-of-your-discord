'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import {
    getTelegram, updateTelegram,
    getDiscordSources, addDiscordSource, deleteDiscordSource,
    getWorkers, createWorker, deleteWorker,
    getWorkerConfig
} from '@/lib/api';

export default function DashboardPage() {
    const router = useRouter();
    const [activeTab, setActiveTab] = useState('telegram');

    // Telegram state
    const [tgToken, setTgToken] = useState('');
    const [tgChatId, setTgChatId] = useState('');
    const [tgSaved, setTgSaved] = useState(false);

    // Discord state
    const [sources, setSources] = useState<any[]>([]);
    const [newSourceId, setNewSourceId] = useState('');
    const [newSourceLabel, setNewSourceLabel] = useState('');

    // Worker state
    const [workers, setWorkers] = useState<any[]>([]);
    const [newWorkerName, setNewWorkerName] = useState('');
    const [lastCreatedKey, setLastCreatedKey] = useState('');

    // Config export
    const [configJson, setConfigJson] = useState('');

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    useEffect(() => {
        const token = localStorage.getItem('token');
        if (!token) {
            router.push('/login');
            return;
        }
        loadData();
    }, []);

    const loadData = async () => {
        try {
            const [sourcesData, workersData] = await Promise.all([
                getDiscordSources(),
                getWorkers()
            ]);
            setSources(sourcesData);
            setWorkers(workersData);

            try {
                const tg = await getTelegram();
                setTgChatId(tg.chat_id);
                setTgSaved(true);
            } catch { }
        } catch (err: any) {
            if (err.response?.status === 401) {
                localStorage.removeItem('token');
                router.push('/login');
            }
        }
    };

    const handleSaveTelegram = async () => {
        setLoading(true);
        try {
            await updateTelegram(tgToken, tgChatId);
            setTgSaved(true);
            setError('');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Failed to save');
        }
        setLoading(false);
    };

    const handleAddSource = async () => {
        if (!newSourceId) return;
        setLoading(true);
        try {
            const source = await addDiscordSource('channel', newSourceId, newSourceLabel || `Channel ${newSourceId}`);
            setSources([...sources, source]);
            setNewSourceId('');
            setNewSourceLabel('');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Failed to add');
        }
        setLoading(false);
    };

    const handleDeleteSource = async (id: number) => {
        await deleteDiscordSource(id);
        setSources(sources.filter(s => s.id !== id));
    };

    const handleCreateWorker = async () => {
        setLoading(true);
        try {
            const worker = await createWorker(newWorkerName || 'default');
            setWorkers([...workers, worker]);
            setLastCreatedKey(worker.api_key);
            setNewWorkerName('');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Failed to create');
        }
        setLoading(false);
    };

    const handleDeleteWorker = async (id: number) => {
        await deleteWorker(id);
        setWorkers(workers.filter(w => w.id !== id));
    };

    const handleExportConfig = async () => {
        try {
            const config = await getWorkerConfig();
            setConfigJson(JSON.stringify(config, null, 2));
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Failed to export');
        }
    };

    const handleLogout = () => {
        localStorage.removeItem('token');
        router.push('/login');
    };

    const tabs = [
        { id: 'telegram', label: '📱 Telegram', icon: '📱' },
        { id: 'discord', label: '💬 Discord', icon: '💬' },
        { id: 'workers', label: '⚙️ Workers', icon: '⚙️' },
        { id: 'export', label: '📥 Export', icon: '📥' },
    ];

    return (
        <div className="min-h-screen p-6">
            <div className="max-w-4xl mx-auto">
                {/* Header */}
                <div className="flex justify-between items-center mb-8">
                    <div>
                        <h1 className="text-2xl font-bold gradient-text">Dashboard</h1>
                        <p className="text-zinc-500 text-sm">Configure your Discord Butler</p>
                    </div>
                    <button onClick={handleLogout} className="text-zinc-500 hover:text-white text-sm">
                        Logout
                    </button>
                </div>

                {/* Tabs */}
                <div className="flex gap-2 mb-6 bg-zinc-900/50 p-1 rounded-lg">
                    {tabs.map(tab => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id)}
                            className={`flex-1 py-3 px-4 rounded-md text-sm font-medium transition ${activeTab === tab.id
                                    ? 'bg-zinc-800 text-white'
                                    : 'text-zinc-500 hover:text-zinc-300'
                                }`}
                        >
                            {tab.label}
                        </button>
                    ))}
                </div>

                {error && (
                    <div className="bg-red-500/10 text-red-500 p-4 rounded-lg mb-6 text-sm">
                        {error}
                    </div>
                )}

                {/* Telegram Tab */}
                {activeTab === 'telegram' && (
                    <div className="card">
                        <h2 className="text-lg font-semibold mb-4">Telegram Bot Configuration</h2>
                        <p className="text-zinc-500 text-sm mb-6">
                            Create a bot via <a href="https://t.me/BotFather" target="_blank" className="text-indigo-400 hover:underline">@BotFather</a>,
                            then paste the token here.
                        </p>

                        <div className="space-y-4">
                            <div>
                                <label className="block text-sm text-zinc-400 mb-2">Bot Token</label>
                                <input
                                    type="password"
                                    value={tgToken}
                                    onChange={(e) => setTgToken(e.target.value)}
                                    className="input"
                                    placeholder="123456789:ABCdefGHIjklMNOpqrsTUVwxyz"
                                />
                            </div>
                            <div>
                                <label className="block text-sm text-zinc-400 mb-2">Chat ID</label>
                                <input
                                    type="text"
                                    value={tgChatId}
                                    onChange={(e) => setTgChatId(e.target.value)}
                                    className="input"
                                    placeholder="Your Telegram user/group ID"
                                />
                            </div>
                            <div className="flex items-center gap-4">
                                <button onClick={handleSaveTelegram} disabled={loading} className="btn-primary">
                                    {loading ? 'Saving...' : 'Save'}
                                </button>
                                {tgSaved && <span className="badge badge-success">✓ Configured</span>}
                            </div>
                        </div>
                    </div>
                )}

                {/* Discord Tab */}
                {activeTab === 'discord' && (
                    <div className="card">
                        <h2 className="text-lg font-semibold mb-4">Discord Channels</h2>
                        <p className="text-zinc-500 text-sm mb-6">
                            Add channel IDs to monitor. Right-click channel → Copy ID.
                        </p>

                        {/* Add new */}
                        <div className="flex gap-2 mb-6">
                            <input
                                value={newSourceId}
                                onChange={(e) => setNewSourceId(e.target.value)}
                                className="input flex-1"
                                placeholder="Channel ID (e.g., 123456789)"
                            />
                            <input
                                value={newSourceLabel}
                                onChange={(e) => setNewSourceLabel(e.target.value)}
                                className="input w-40"
                                placeholder="Label (optional)"
                            />
                            <button onClick={handleAddSource} disabled={loading} className="btn-primary">
                                Add
                            </button>
                        </div>

                        {/* List */}
                        <div className="space-y-2">
                            {sources.length === 0 ? (
                                <p className="text-zinc-600 text-sm">No channels added yet.</p>
                            ) : (
                                sources.map(s => (
                                    <div key={s.id} className="flex justify-between items-center bg-zinc-900 p-3 rounded-lg">
                                        <div>
                                            <span className="font-medium">{s.label || 'Channel'}</span>
                                            <span className="text-zinc-500 text-sm ml-2">({s.source_id})</span>
                                        </div>
                                        <button
                                            onClick={() => handleDeleteSource(s.id)}
                                            className="text-red-500 hover:text-red-400 text-sm"
                                        >
                                            Remove
                                        </button>
                                    </div>
                                ))
                            )}
                        </div>
                    </div>
                )}

                {/* Workers Tab */}
                {activeTab === 'workers' && (
                    <div className="card">
                        <h2 className="text-lg font-semibold mb-4">Worker API Keys</h2>
                        <p className="text-zinc-500 text-sm mb-6">
                            Generate API keys for your self-hosted workers.
                        </p>

                        {/* Create new */}
                        <div className="flex gap-2 mb-6">
                            <input
                                value={newWorkerName}
                                onChange={(e) => setNewWorkerName(e.target.value)}
                                className="input flex-1"
                                placeholder="Worker name (e.g., vps-1)"
                            />
                            <button onClick={handleCreateWorker} disabled={loading} className="btn-primary">
                                Generate Key
                            </button>
                        </div>

                        {/* Show last created key */}
                        {lastCreatedKey && (
                            <div className="bg-green-500/10 border border-green-500/30 p-4 rounded-lg mb-6">
                                <p className="text-sm text-green-400 mb-2">⚠️ Save this key! It won't be shown again.</p>
                                <code className="text-green-300 text-sm break-all">{lastCreatedKey}</code>
                                <button
                                    onClick={() => navigator.clipboard.writeText(lastCreatedKey)}
                                    className="ml-4 text-green-400 hover:text-green-300 text-sm"
                                >
                                    Copy
                                </button>
                            </div>
                        )}

                        {/* List */}
                        <div className="space-y-2">
                            {workers.map(w => (
                                <div key={w.id} className="flex justify-between items-center bg-zinc-900 p-3 rounded-lg">
                                    <div>
                                        <span className="font-medium">{w.name}</span>
                                        <span className={`badge ml-2 ${w.status === 'active' ? 'badge-success' : 'badge-warning'}`}>
                                            {w.status}
                                        </span>
                                    </div>
                                    <button
                                        onClick={() => handleDeleteWorker(w.id)}
                                        className="text-red-500 hover:text-red-400 text-sm"
                                    >
                                        Revoke
                                    </button>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Export Tab */}
                {activeTab === 'export' && (
                    <div className="card">
                        <h2 className="text-lg font-semibold mb-4">Export Worker Config</h2>
                        <p className="text-zinc-500 text-sm mb-6">
                            Download configuration for your Docker worker.
                        </p>

                        <button onClick={handleExportConfig} className="btn-primary mb-6">
                            📥 Generate Config
                        </button>

                        {configJson && (
                            <div className="bg-zinc-900 p-4 rounded-lg">
                                <div className="flex justify-between items-center mb-2">
                                    <span className="text-sm text-zinc-400">config.json</span>
                                    <button
                                        onClick={() => navigator.clipboard.writeText(configJson)}
                                        className="text-indigo-400 hover:text-indigo-300 text-sm"
                                    >
                                        Copy
                                    </button>
                                </div>
                                <pre className="text-sm text-green-400 overflow-auto max-h-64">
                                    {configJson}
                                </pre>
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
