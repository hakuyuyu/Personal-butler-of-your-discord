import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'https://discord-butler-api.onrender.com';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// Auth
export const signup = async (email: string, password: string) => {
  const res = await api.post('/auth/signup', { email, password });
  return res.data;
};

export const login = async (email: string, password: string) => {
  const res = await api.post('/auth/login', { email, password });
  return res.data;
};

// Telegram
export const getTelegram = async () => {
  const res = await api.get('/telegram');
  return res.data;
};

export const updateTelegram = async (bot_token: string, chat_id: string) => {
  const res = await api.put('/telegram', { bot_token, chat_id });
  return res.data;
};

// Discord Sources
export const getDiscordSources = async () => {
  const res = await api.get('/discord_sources');
  return res.data;
};

export const addDiscordSource = async (source_type: string, source_id: string, label: string) => {
  const res = await api.post('/discord_sources', { source_type, source_id, label });
  return res.data;
};

export const deleteDiscordSource = async (id: number) => {
  const res = await api.delete(`/discord_sources/${id}`);
  return res.data;
};

// Workers
export const getWorkers = async () => {
  const res = await api.get('/workers');
  return res.data;
};

export const createWorker = async (name: string) => {
  const res = await api.post('/workers', { name });
  return res.data;
};

export const deleteWorker = async (id: number) => {
  const res = await api.delete(`/workers/${id}`);
  return res.data;
};

// Config Export
export const getWorkerConfig = async () => {
  const res = await api.get('/worker');
  return res.data;
};

export default api;
