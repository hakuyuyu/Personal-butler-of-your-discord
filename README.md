# Personal Butler of Your Discord

A multi-user SaaS platform for managing Discord → Telegram relays. Each user can configure their own relay with isolated workers.

## Architecture

```
├── backend/          # FastAPI API server
│   └── app/          # Auth, Config, Worker management
├── frontend/         # Next.js dashboard
│   └── src/          # Login, Dashboard, Settings
└── worker_template/  # Per-user relay bot
    └── src/          # Discord/Telegram relay logic
```

## Quick Start

### 1. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Create .env file
echo "DISCORD_CLIENT_ID=your_client_id" > .env
echo "DISCORD_CLIENT_SECRET=your_secret" >> .env
echo "SECRET_KEY=$(openssl rand -hex 32)" >> .env
echo "FRONTEND_URL=http://localhost:3000" >> .env

# Run
uvicorn app.main:app --reload
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 3. Discord OAuth Setup

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to OAuth2 → General
4. Add redirect URL: `http://localhost:8000/auth/discord/callback`
5. Copy Client ID and Client Secret to backend `.env`

## Features

- **Discord OAuth Login** - Users authenticate with their Discord account
- **Per-User Configuration** - Each user manages their own tokens and channels
- **Isolated Workers** - Each user's relay runs as a separate process
- **Premium/Regular Routing** - Route alerts based on ticker classification
- **AI Enrichment** - Optional Gemini-powered market analysis

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/auth/discord/login` | GET | Start OAuth flow |
| `/auth/discord/callback` | GET | OAuth callback |
| `/config/` | GET/POST | User configuration |
| `/workers/start` | POST | Start user's worker |
| `/workers/stop` | POST | Stop user's worker |
| `/workers/status` | GET | Get worker status |

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, SQLite
- **Frontend**: Next.js 14, TypeScript, Tailwind CSS
- **Worker**: discord.py-self, python-telegram-bot
- **Auth**: Discord OAuth2, JWT

## License

MIT
