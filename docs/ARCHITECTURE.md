# Opportunity Radar — Master System Architecture v2

**Project:** Opportunity Radar  
**Architecture Version:** 2.0  
**Status:** Architecture Frozen — Ready for Ingestion Pipeline  
**Primary Stack:** Next.js + FastAPI + PostgreSQL + n8n + Docker  
**Architecture Principle:** Simple MVP architecture with clean production-oriented boundaries  

---

# 1. Product Objective

Opportunity Radar automatically discovers relevant:

* Jobs
* Internships
* Hackathons
* Competitions
* Fellowships
* Other career opportunities

from multiple external sources.

It then:

1. Fetches opportunities.
2. Converts source-specific data into a canonical format.
3. Validates and normalizes the data.
4. Deduplicates opportunities.
5. Stores them in PostgreSQL.
6. Matches them against user preferences.
7. Uses AI for deeper semantic evaluation when appropriate.
8. Sends qualified opportunities through notification channels.
9. Presents opportunities through a web dashboard.

The core product pipeline is:

```text
External Sources
       ↓
Source Adapter
       ↓
Fetch
       ↓
Normalize
       ↓
Validate
       ↓
Deduplicate
       ↓
PostgreSQL
       ↓
Stage 1 Rule Matching
       ↓
Stage 2 AI Evaluation
       ↓
Qualification Decision
       ↓
Notification
       ↓
Next.js Dashboard
```

---

# 2. Architecture Principles

The project follows these principles:

### P1 — One source of truth
PostgreSQL is the system of record for Opportunity Radar application data.

### P2 — Clear responsibility boundaries
Each technology has one primary responsibility:
> **n8n coordinates. FastAPI thinks. PostgreSQL remembers. Next.js presents. External adapters collect. AI enriches. Notification channels deliver.**

### P3 — Backend owns business logic
Business rules must not be duplicated in Next.js or n8n.

### P4 — n8n is an orchestrator
n8n schedules and coordinates workflows. It does not become the application's business-logic layer.

### P5 — APIs are the integration boundary
Frontend and n8n communicate with FastAPI through defined REST APIs.

### P6 — Source adapters are pluggable
Adding a new source should not require rewriting the ingestion engine.

### P7 — Deterministic logic before AI
Use inexpensive deterministic matching first. Use AI only when additional semantic reasoning provides value.

### P8 — Idempotency over false exactly-once claims
The system prevents duplicate processing and notification records via database constraints. External notification delivery is not assumed to be exactly-once.

### P9 — Simple before scalable
Do not introduce Redis, Kafka, Celery, Kubernetes, Microservices, or Vector databases until actual requirements justify them.

### P10 — Architecture before implementation
Major architectural decisions are manually reviewed and frozen before delegating implementation to an AI coding agent.

---

# 3. High-Level System Architecture

```text
                         ┌──────────────────────────┐
                         │     External Sources     │
                         │                          │
                         │ Job APIs                 │
                         │ Company Career Pages     │
                         │ Hackathon APIs/RSS       │
                         │ Internship Platforms     │
                         └────────────┬─────────────┘
                                      │
                                      ▼
                         ┌──────────────────────────┐
                         │       FastAPI Backend    │
                         │                          │
                         │ API Layer                │
                         │ Source Adapters          │
                         │ Ingestion Engine         │
                         │ Normalization            │
                         │ Deduplication            │
                         │ Matching Engine          │
                         │ AI Evaluation            │
                         │ Notification Service     │
                         └────────────┬─────────────┘
                                      │
                                      ▼
                         ┌──────────────────────────┐
                         │      PostgreSQL 16       │
                         │                          │
                         │ Users                    │
                         │ Sources                  │
                         │ Opportunities            │
                         │ Skills                   │
                         │ Preferences              │
                         │ Notifications            │
                         └──────────────────────────┘
                                      ▲
                                      │
                         ┌────────────┴─────────────┐
                         │           n8n            │
                         │                          │
                         │ Scheduler                │
                         │ Workflow Orchestration   │
                         │ Retry/Coordination       │
                         └──────────────────────────┘

             ┌───────────────────────────────┐
             │          Next.js              │
             │          Frontend             │
             │                               │
             │ Dashboard                     │
             │ Opportunity Feed              │
             │ Opportunity Details           │
             │ Preferences                   │
             │ Sources                       │
             │ Notifications                 │
             └───────────────┬───────────────┘
                             │
                             │ REST API
                             ▼
                       FastAPI Backend


                         Notification
                              │
               ┌──────────────┼──────────────┐
               ▼              ▼              ▼
            Telegram        Email          Future
```

---

# 4. Technology Stack

## Frontend
* Next.js (App Router)
* React 18+
* TypeScript
* Tailwind CSS
* REST API integration with FastAPI

## Backend
* Python 3.11+
* FastAPI
* Pydantic v2
* SQLAlchemy 2.x (asyncio)
* asyncpg
* httpx
* pytest & pytest-asyncio

## Database
* PostgreSQL 16 (Relational System of Record)

## Automation
* n8n v2.x

## AI
* Modular LLM Service (Google Gemini / OpenAI compatible interface with strict Pydantic JSON schema output and deterministic fallback).

## Containerization
* Docker & Docker Compose

---

# 5. Repository Architecture

```text
opportunity-radar/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── lib/
│   ├── hooks/
│   ├── types/
│   ├── public/
│   ├── tests/
│   ├── Dockerfile
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── logging.py
│   │   │   └── security.py
│   │   │
│   │   ├── api/
│   │   │   └── routes/
│   │   │
│   │   ├── db/
│   │   │   ├── database.py
│   │   │   └── models/
│   │   │
│   │   ├── schemas/
│   │   │
│   │   ├── services/
│   │   │
│   │   ├── ingestion/
│   │   │   ├── base.py
│   │   │   ├── adapters/
│   │   │   ├── normalizer.py
│   │   │   ├── validator.py
│   │   │   └── deduplicator.py
│   │   │
│   │   ├── matching/
│   │   │   ├── deterministic.py
│   │   │   └── evaluator.py
│   │   │
│   │   ├── ai/
│   │   │   ├── provider.py
│   │   │   ├── evaluator.py
│   │   │   └── prompts/
│   │   │
│   │   └── notifications/
│   │       ├── service.py
│   │       └── channels/
│   │
│   ├── migrations/
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── README.md
│
├── n8n/
│   ├── workflows/
│   └── README.md
│
├── database/
│   └── README.md
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API_CONTRACT.md
│   ├── DATABASE_DESIGN.md
│   ├── INGESTION.md
│   ├── MATCHING.md
│   ├── AI.md
│   ├── NOTIFICATIONS.md
│   ├── N8N.md
│   ├── DOCKER.md
│   └── MVP_ROADMAP.md
│
├── scripts/
│   ├── seed.py
│   └── smoke_test.sh
│
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

# 6. Canonical Opportunity Model

Every source adapter converts source-specific data into one canonical internal representation:

```python
class CanonicalOpportunity(BaseModel):
    source_id: UUID
    external_id: Optional[str] = None
    title: str
    company: Optional[str] = None
    description: Optional[str] = None
    url: str
    opportunity_type: str  # job, internship, hackathon, competition, fellowship, scholarship, other
    location: Optional[str] = None
    remote: bool = False
    experience_level: Optional[str] = None  # intern, entry, mid, senior, lead
    application_deadline: Optional[datetime] = None
    published_at: Optional[datetime] = None
    salary_min: Optional[Decimal] = None
    salary_max: Optional[Decimal] = None
    currency: Optional[str] = None
    skills: List[str] = []
    content_hash: Optional[str] = None
```

---

# 7. Deduplication Strategy

The system enforces a 4-level deduplication hierarchy:

* **Level 1**: `source_id` + `external_id` (Primary external platform ID)
* **Level 2**: Canonical normalized URL (Strips `utm_*`, `ref`, `fbclid`, `gclid`, session query params)
* **Level 3**: Content Hash: `SHA-256(normalized title + normalized company + normalized description[:500])`
* **Level 4**: Fallback: `normalized title + normalized company` for active listings

---

# 8. Two-Stage Matching & AI Evaluation

### Stage 1: Deterministic Matcher
* **Skills ($50\%$)**: Required skills intersection with user target skills + token keyword presence.
* **Target Role ($20\%$)**: Title match against user's target roles.
* **Location/Remote ($15\%$)**: Geographic match or remote preference fulfillment.
* **Experience Level ($10\%$)**: Tier match (`intern`, `entry`, `mid`, etc.).
* **Opportunity Type ($5\%$)**: Category match (`job`, `internship`, `hackathon`, etc.).

### Stage 2: AI Semantic Evaluation
* Triggered **only** when Stage 1 score meets user's `minimum_match_score` (default: 70).
* Output: JSON schema validated (`relevance_score`, `recommendation`, `matched_skills`, `missing_skills`, `urgency`, `reasoning`).
* Fallback: If AI fails/times out, system gracefully uses the Stage 1 deterministic score.

---

# 9. Architecture Freeze Gates Status

* **Gate 1 — Infrastructure**: **PASSED** (Docker + PostgreSQL 16 + n8n operational)
* **Gate 2 — Application Foundation**: **PASSED** (FastAPI backend + PostgreSQL integration, 18/18 tests passing)
* **Gate 3 — Source**: **READY** (Select & verify first real live source)
* **Gate 4 — Ingestion**: Ingestion engine & deduplication
* **Gate 5 — Matching**: Deterministic scoring formula
* **Gate 6 — AI**: LLM structured output & fallback
* **Gate 7 — Notification**: Telegram dispatcher & idempotency
* **Gate 8 — n8n**: Orchestration workflow
* **Gate 9 — Frontend**: Next.js Dashboard
* **Gate 10 — Final Integration**: End-to-end verification
