# Option B2: User-Run Worker Runbook

This guide explains how to deploy the Discord-to-Telegram relay worker on your own VPS or local machine using Docker.

## 1. Prerequisites

- **Docker** and **Docker Compose** installed.
- **Discord User Token** (since you are listening to channels you don't own).
  - *Warning*: Using user tokens (self-bots) is against Discord ToS. Use at your own risk.
- **Telegram Bot Token** and **Chat ID**.
- **DeepSeek API Key** (optional, for AI enrichment).

## 2. Configuration

1. **Navigate to `worker_template` directory.**
2. **Create `.env` file** (copy from `.env.example`):
   ```bash
   cp .env.example .env
   ```
3. **Edit `.env`**:
   ```ini
   DISCORD_BOT_TOKEN="your_discord_user_token"
   
   TELEGRAM_BOT_TOKEN="your_telegram_bot_token"
   TELEGRAM_CHAT_ID="your_telegram_chat_id"
   
   # Comma-separated list of Channel IDs to monitor
   DISCORD_CHANNEL_IDS="123456789,987654321"
   # OR Monitor specific user IDs (across any channel the account sees)
   DISCORD_USER_IDS=""
   
   # AI Enrichment
   ENABLE_ENRICHMENT=true
   DEEPSEEK_API_KEY="sk-..."
   ```

4. **Customize Feed Contracts (`contracts.json`)**:
   - The worker uses `contracts.json` to understand "Bullish Put" vs "Bearish Call" rules per source.
   - Edit `contracts.json` if you have specific sources with unique semantics.
   - Default rules handle standard "BTO/STO" and "Bullish/Bearish" flows.

## 3. Deployment (Docker)

### Build the Image
```bash
cd worker_template
docker build -t discord-butler-worker .
```

### Run the Container
We mount a volume for the SQLite database so deduplication state persists across restarts.

```bash
docker run -d \
  --name discord-butler \
  --restart unless-stopped \
  --env-file .env \
  -v $(pwd)/data:/app/data \
  discord-butler-worker
```

## 4. Operational Monitoring

### View Logs
```bash
docker logs -f discord-butler
```

### Health Check
- The worker prints "Sending Heartbeat" (if configured) or simply logs processed messages.
- Watch for "Connected to Discord" in logs.

### Updating
1. `docker stop discord-butler`
2. `docker rm discord-butler`
3. `docker rmi discord-butler-worker`
4. Pull/Update code.
5. Build and Run again.

## 5. Troubleshooting

- **No messages sent?**
  - Check `DISCORD_CHANNEL_IDS`.
  - Check if the Discord account actually has access to those channels.
  - Check `TELEGRAM_CHAT_ID` (send a test message to your bot to verify).
- **Duplicate messages?**
  - The worker uses `state.db` to track message IDs. Ensure the `/app/data` volume is mounted correctly.
- **"401 Unauthorized" from Discord?**
  - Your token might be expired or invalid. Get a new user token.
