# Opportunity Radar — MVP Implementation Roadmap

## Strategic Goal & Critical Definition of Done

The primary milestone of this roadmap is to achieve **one complete, verified, end-to-end opportunity discovery and notification loop** before building complex ancillary features:

$$\text{REAL SOURCE} \rightarrow \text{FETCH} \rightarrow \text{PARSE} \rightarrow \text{NORMALIZE} \rightarrow \text{DEDUPLICATE} \rightarrow \text{POSTGRESQL} \rightarrow \text{RULE MATCH} \rightarrow \text{AI EVALUATION} \rightarrow \text{TELEGRAM NOTIFICATION} \rightarrow \text{STATUS RECORDED}$$

---

## Roadmap Phases

```mermaid
gantt
    title Opportunity Radar Implementation Timeline
    dateFormat  X
    axisFormat %d

    section Foundation
    Phase 0: Infrastructure & Live DB (Verified) :done, p0, 0, 1
    Phase 1: Backend Foundation & API Core       :active, p1, 1, 2
    section Data Pipeline
    Phase 2: Ingestion & Deduplication Pipeline :p2, 2, 3
    Phase 3: Stage 1 Deterministic Matcher      :p3, 3, 4
    section Intelligence & Alerts
    Phase 4: Stage 2 AI Semantic Evaluator      :p4, 4, 5
    Phase 5: Notification Service (Telegram)    :p5, 5, 6
    section Automation & Polish
    Phase 6: n8n Orchestration Workflow         :p6, 6, 7
    Phase 7: Frontend Dashboard (Lightweight)   :p7, 7, 8
    Phase 8: Additional Sources & Scaling       :p8, 8, 9
    Phase 9: Observability & End-to-End Tests   :p9, 9, 10
```

---

### Phase 0: Infrastructure (Completed & Verified)
* **Components**: Docker Compose (`docker-compose.yml`), PostgreSQL 16 container, n8n v2.36.8 container.
* **Database State**: 6 application tables verified, 1 active user (`Ans`), 1 active source, 1 test opportunity, 1 user preference profile.
* **Acceptance Criteria**: Docker containers healthy, internal network resolution confirmed, database queries successful.

---

### Phase 1: Backend Foundation
* **Components**:
  * FastAPI application scaffolding inside `backend/` (`app/main.py`, `app/core/`, `app/db/`).
  * SQLAlchemy async connection manager (`asyncpg`) connecting to `postgres:5432` inside Docker.
  * Pydantic schemas corresponding to existing database models.
  * Core CRUD routers: `/api/health`, `/api/sources`, `/api/opportunities`, `/api/users`.
* **Dependencies**: `fastapi`, `uvicorn`, `sqlalchemy[asyncio]`, `asyncpg`, `pydantic-settings`.
* **APIs**:
  * `GET /api/health`
  * `GET /api/sources`, `POST /api/sources`
  * `GET /api/users/{id}/preferences`, `PUT /api/users/{id}/preferences`
* **Database Usage**: Read and write access to `users`, `user_preferences`, `sources`.
* **Acceptance Criteria**: `GET /api/health` returns status `healthy` and verifies DB connection; `GET /api/users/{id}` returns the existing test user.

---

### Phase 2: Ingestion, Normalization & Deduplication
* **Components**:
  * `BaseSourceAdapter` abstract base class.
  * First real source adapter (e.g. *Arbeitnow Job Board API* or *Remotive public tech feed* — stable, structured, open JSON/RSS with real job/internship listings).
  * Canonical normalization parser & content hashing engine (`SHA-256`).
  * Deduplication manager with 4-tier match checking.
  * Batch opportunity & skill upsert service.
* **Dependencies**: `httpx`, `beautifulsoup4`.
* **APIs**: `POST /api/sources/{id}/ingest`, `POST /api/opportunities`.
* **Database Usage**: Upserts into `opportunities` and `opportunity_skills`, updates `sources.last_checked_at`.
* **Acceptance Criteria**: Ingests real listings from the selected public source into PostgreSQL without creating duplicates upon repeated runs.

---

### Phase 3: Deterministic Rule-Based Matching (Stage 1)
* **Components**:
  * `MatchingService` with weighted heuristic scoring:
    * Skills ($50\%$), Role Title ($20\%$), Location/Remote ($15\%$), Experience Level ($10\%$), Type ($5\%$).
  * Skill normalizer & token extractor (matching variations like `Postgres` $\leftrightarrow$ `PostgreSQL`, `ML` $\leftrightarrow$ `Machine Learning`).
  * Threshold evaluation against `user_preferences.minimum_match_score`.
* **Dependencies**: Pure Python (`re`, standard library).
* **APIs**: `POST /api/matching/users/{user_id}`.
* **Database Usage**: Reads `opportunities`, `opportunity_skills`, and `user_preferences`.
* **Acceptance Criteria**: Running matcher for user `Ans` against the existing `Machine Learning Engineer Intern` opportunity yields a match score $\ge 90\%$ with explicit matched skills breakdown.

---

### Phase 4: AI Semantic Evaluation (Stage 2)
* **Components**:
  * `AIService` using Google Gemini API (or structured LLM interface).
  * Strict schema validator using Pydantic (`AIAnalysisResponse`).
  * Token-optimized system prompt instructing the model to output relevance score ($0-100$), fit reasoning (2 sentences), and urgency rating.
  * Resilience layer: Timeout fallback to Stage 1 score on LLM failure.
* **Dependencies**: `google-genai` or standard OpenAI-compatible client.
* **APIs**: Integrated into `POST /api/matching/users/{user_id}`.
* **Database Usage**: Real-time evaluation of Stage 1 qualifying records.
* **Acceptance Criteria**: AI returns validated JSON with semantic score and concise explanation for high-scoring matches.

---

### Phase 5: Notification Service (Telegram Channel)
* **Components**:
  * `NotificationService` channel abstraction.
  * `TelegramChannel` adapter formatting messages with markdown, match score, key skills, and application link.
  * Idempotency check utilizing database constraint `unique_user_opportunity_channel`.
* **Dependencies**: `httpx`.
* **APIs**: `GET /api/notifications`, `POST /api/notifications/dispatch`.
* **Database Usage**: Inserts/updates `notifications` table (`pending` $\rightarrow$ `sent` or `failed`).
* **Acceptance Criteria**: A qualified match sends a formatted Telegram message to the user's chat ID, records the dispatch in PostgreSQL, and blocks duplicate sends.

---

### Phase 6: n8n Orchestration Workflow
* **Components**:
  * First end-to-end n8n workflow: Schedule $\rightarrow$ Fetch Active Sources $\rightarrow$ Trigger Ingestion $\rightarrow$ Run Matching $\rightarrow$ Dispatch Notifications.
  * Error boundary nodes in n8n ensuring single source failures do not abort downstream tasks.
* **Dependencies**: n8n Webhook / HTTP Request nodes.
* **APIs**: Invokes FastAPI endpoints exclusively.
* **Database Usage**: None directly from n8n (FastAPI handles all DB interactions).
* **Acceptance Criteria**: Triggering the n8n workflow runs the full pipeline unattended and delivers notifications to Telegram.

---

### Phase 7: Frontend Dashboard (Post-MVP)
* **Components**: Lightweight UI (React / Next.js or FastAPI Jinja2 + Tailwind) featuring:
  * Opportunities feed with match badges.
  * User preferences editor.
  * Notification history log.
* **APIs**: Consumes all `/api/*` endpoints.

---

### Phase 8: Additional Sources & Scaling
* **Components**:
  * Hackathon adapter (e.g., Devpost / MLH RSS feeds).
  * GreenHouse / Lever public job board adapters.
  * Multi-channel notifications (Discord webhooks, Email via Resend/SMTP).

---

### Phase 9: Observability, Hardening & End-to-End Testing
* **Components**:
  * Pytest test suite covering normalization, deduplication, rule matcher, and notification idempotency.
  * Structured JSON error logging and latency metrics.

