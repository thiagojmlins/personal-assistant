# Personal Assistant API

A FastAPI backend that serves an **ESP32-S3 1.54-inch e-Paper display** with real-time personal data: weather, Google Calendar, Gmail, WhatsApp messages, currency rates, and voice note transcription.

## Features

| Endpoint | Description |
|---|---|
| `GET /dashboard` | All data in one call — primary endpoint for the ESP32 |
| `GET /weather` | Current conditions + tomorrow's forecast (Open-Meteo, no API key) |
| `GET /calendar/upcoming` | Next 5 Google Calendar events |
| `GET /gmail/recent` | Last 5 Gmail inbox messages (headers only) |
| `GET /whatsapp/recent` | Last 5 WhatsApp messages via Baileys bridge |
| `GET /currency` | USD/EUR → BRL rates (AwesomeAPI, no API key) |
| `POST /notes/upload` | Upload audio → transcribe with OpenAI Whisper → save note |
| `GET /notes` | List all voice notes |
| `GET /notes/{id}` | Get a single note |
| `DELETE /notes/{id}` | Delete a note |
| `GET /health` | Service health check |

Interactive API docs available at `http://localhost:8000/docs` when running.

---

## Requirements

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) (package manager)
- Node.js 18+ (for the WhatsApp bridge only)
- A Google Cloud project with Calendar and Gmail APIs enabled
- An OpenAI API key (for Whisper transcription)

---

## Installation

```bash
git clone https://github.com/thiagojmlins/personal-assistant.git
cd personal-assistant
uv sync --extra dev
```

---

## Configuration

Copy the example environment file and fill in your values:

```bash
cp .env.example .env
```

### `.env` reference

```env
# A strong random secret shared with the ESP32
API_KEY=your-strong-random-secret

# Your location (used for weather)
WEATHER_LAT=-23.5505
WEATHER_LON=-46.6333
WEATHER_TIMEZONE=America/Sao_Paulo

# Google OAuth — see setup below
GOOGLE_CREDENTIALS_FILE=credentials/google_credentials.json
GOOGLE_TOKEN_FILE=credentials/token.json
GOOGLE_CALENDAR_ID=primary          # or a specific calendar ID

# WhatsApp bridge (Node.js process, runs locally)
WHATSAPP_BRIDGE_URL=http://localhost:3001
WHATSAPP_BRIDGE_SECRET=another-random-secret

# OpenAI Whisper
OPENAI_API_KEY=sk-...
WHISPER_USE_LOCAL=false              # set true to run Whisper locally (CPU, slow)

# Database — SQLite by default, no setup required
DATABASE_URL=sqlite+aiosqlite:///./data/notes.db

# Cache TTLs in seconds
WEATHER_CACHE_TTL=900       # 15 min
CURRENCY_CACHE_TTL=1800     # 30 min
CALENDAR_CACHE_TTL=300      # 5 min
GMAIL_CACHE_TTL=300
WHATSAPP_CACHE_TTL=300
```

---

## Google Setup (Calendar + Gmail)

This is a **one-time** process. After it, the API refreshes the token automatically.

1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create a project.
2. Enable the **Google Calendar API** and **Gmail API**.
3. Create an **OAuth 2.0 Client ID** (Application type: Desktop app).
4. Download the JSON file and save it as `credentials/google_credentials.json`.
5. Run the auth script — it opens a browser for you to grant access:

```bash
uv run scripts/setup_google_auth.py
```

The token is saved to `credentials/token.json` and used on every subsequent start.

---

## WhatsApp Setup (Baileys Bridge)

WhatsApp has no official personal API, so this project uses [Baileys](https://github.com/WhiskeySockets/Baileys) — a Node.js library that implements the WhatsApp Web multi-device protocol without requiring a browser.

The bridge runs as a separate process alongside the FastAPI server and exposes a minimal HTTP API on `127.0.0.1:3001` (never public-facing).

### First run

```bash
cd bridge
npm install
WHATSAPP_BRIDGE_SECRET=your-bridge-secret node index.js
```

A QR code will appear in the terminal. Scan it with your phone via **WhatsApp → Linked Devices → Link a Device**. The session is saved in `bridge/auth_info/` — subsequent restarts reconnect automatically without scanning.

### Environment variable

Set `WHATSAPP_BRIDGE_SECRET` to the same value as in your `.env` file. The FastAPI service uses this shared secret when calling the bridge.

If the bridge is unreachable, the `/whatsapp/recent` endpoint returns an empty list instead of an error, so the rest of the dashboard still works.

---

## Running

### Development

Start both the API and the WhatsApp bridge together:

```bash
./scripts/run_dev.sh
```

Or run them separately:

```bash
# Terminal 1 — WhatsApp bridge
cd bridge && node index.js

# Terminal 2 — FastAPI
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Making requests

All endpoints (except `/health` and `/`) require the `Authorization` header:

```bash
curl -H "Authorization: Bearer your-api-key" http://localhost:8000/dashboard
curl -H "Authorization: Bearer your-api-key" http://localhost:8000/weather
curl -H "Authorization: Bearer your-api-key" http://localhost:8000/currency
```

Upload a voice note:

```bash
curl -X POST \
  -H "Authorization: Bearer your-api-key" \
  -F "audio=@recording.wav" \
  http://localhost:8000/notes/upload
```

---

## ESP32 Integration

The ESP32 calls `GET /dashboard` every 5 minutes and renders the response on the e-Paper display.

### Sample dashboard response

```json
{
  "weather": {
    "temp_c": 18.2,
    "condition": "Partly cloudy",
    "humidity": 72,
    "tomorrow_max": 22.0,
    "tomorrow_min": 15.0,
    "tomorrow_condition": "Rain"
  },
  "next_event": { "title": "Team Standup", "start": "10:00", "date": "Today" },
  "emails": [
    { "from": "Alice", "subject": "Re: Q3 Plan" }
  ],
  "currency": { "USD_BRL": 5.24, "EUR_BRL": 5.71 },
  "latest_wa": { "from": "Alice", "preview": "Are you free at 3pm?" },
  "refreshed_at": "2026-06-05T10:00:00+00:00"
}
```

**Payload size** is kept under 1 KB to fit comfortably in the ESP32 heap. String fields are truncated: event titles to 30 chars, email subjects to 35 chars, WhatsApp previews to 45 chars.

### ESP32 sketch notes

- Use `WiFiClientSecure` with HTTPS when deployed behind nginx + Let's Encrypt.
- Parse the response with [ArduinoJson](https://arduinojson.org/).
- Set the `Authorization` header: `client.addHeader("Authorization", "Bearer " + apiKey)`.
- A 5-minute polling interval is a good default — e-Paper refresh takes 2–4 seconds anyway.

---

## Tests

```bash
# Run all tests
uv run pytest

# With coverage report
uv run pytest --cov=app --cov-report=term-missing
```

Tests mock all external HTTP calls (Open-Meteo, AwesomeAPI, Baileys bridge) using `respx`. Google and Whisper services require real credentials so they are tested with `unittest.mock`. The dashboard test asserts the payload stays under 1 KB.

---

## VPS Deployment

### nginx reverse proxy

Place the API behind nginx with TLS. Example `/etc/nginx/sites-available/assistant`:

```nginx
server {
    listen 443 ssl;
    server_name yourdomain.com;

    ssl_certificate     /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### systemd services

**`/etc/systemd/system/personal-assistant.service`**

```ini
[Unit]
Description=Personal Assistant API
After=network.target

[Service]
User=youruser
WorkingDirectory=/home/youruser/personal-assistant
EnvironmentFile=/home/youruser/personal-assistant/.env
ExecStart=/home/youruser/personal-assistant/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

**`/etc/systemd/system/whatsapp-bridge.service`**

```ini
[Unit]
Description=WhatsApp Baileys Bridge
After=network.target

[Service]
User=youruser
WorkingDirectory=/home/youruser/personal-assistant/bridge
EnvironmentFile=/home/youruser/personal-assistant/.env
ExecStart=/usr/bin/node index.js
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable personal-assistant whatsapp-bridge
sudo systemctl start personal-assistant whatsapp-bridge
```

---

## Architecture

```
ESP32 (e-Paper)
    │  HTTPS  GET /dashboard every 5 min
    ▼
nginx (TLS termination)
    │
    ▼
FastAPI (uvicorn)  ←── asyncio.gather() all services in parallel
    ├── Open-Meteo API        (weather, no auth)
    ├── AwesomeAPI            (currency, no auth)
    ├── Google Calendar API   (OAuth2 token auto-refreshed)
    ├── Gmail API             (same token)
    ├── Baileys bridge        (127.0.0.1:3001, shared secret)
    │       └── WhatsApp Web protocol
    └── SQLite (notes.db)
            └── OpenAI Whisper API  (on upload)
```

### Caching

Every external service result is cached in-process with a TTL. This prevents rate-limiting and keeps the ESP32 response fast even if an upstream service is slow.

| Service | TTL |
|---|---|
| Weather | 15 min |
| Currency | 30 min |
| Calendar | 5 min |
| Gmail | 5 min |
| WhatsApp | 5 min |

---

## Project Structure

```
personal-assistant/
├── app/
│   ├── main.py              # App factory, lifespan, router registration
│   ├── config.py            # Settings (pydantic-settings, reads .env)
│   ├── dependencies.py      # API key auth dependency
│   ├── cache.py             # TTLCache instances + cached() helper
│   ├── routers/             # One router per feature
│   ├── services/            # Business logic + external API calls
│   ├── schemas/             # Pydantic v2 request/response models
│   ├── models/              # SQLAlchemy ORM models
│   └── db/                  # Async engine + session factory
├── bridge/
│   ├── index.js             # Express + Baileys WhatsApp bridge
│   └── package.json
├── scripts/
│   ├── setup_google_auth.py # One-time Google OAuth2 flow
│   └── run_dev.sh           # Start API + bridge together
├── tests/                   # pytest-asyncio + respx mocks
├── credentials/             # gitignored — google_credentials.json, token.json
├── data/                    # gitignored — notes.db
├── uploads/                 # gitignored — temp audio files
├── pyproject.toml
└── .env.example
```

---

## License

MIT
