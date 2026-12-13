# Huntra AI

AI-powered opportunity intelligence platform that automatically discovers jobs, internships, and hackathons across ATS feeds and job boards, deduplicates listings, scores fit deterministically and with Gemini AI, and delivers instant Telegram alerts.

## Architecture

- **Frontend**: Next.js 15, TypeScript, Tailwind CSS (`frontend/`)
- **Backend**: FastAPI, SQLAlchemy (async), PostgreSQL (`backend/`)
- **AI & Agent Layer**: Deterministic 100-point matching + Google Gemini semantic evaluation & career intelligence agent (`backend/app/agent/`, `backend/app/ai/`)
- **Orchestration**: n8n automated scheduling & workflow pipeline (`n8n/`)
- **Source Adapters**: Greenhouse, Lever, RemoteOK, Remotive, Brabble, Hack Club, TheirStack, and Job Opportunities API (`backend/app/ingestion/adapters/`)

## Quick Start

```bash
cp .env.example .env
docker compose up -d
```

- **Frontend**: `http://localhost:3000`
- **Backend API Docs**: `http://localhost:8000/docs`
- **n8n**: `http://localhost:5678`
