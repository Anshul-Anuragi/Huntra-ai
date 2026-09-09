# Opportunity Radar — n8n Orchestration Architecture

## 1. Orchestrator Boundaries

n8n serves exclusively as the **scheduler and coordinator**:
* It triggers scheduled cron jobs (e.g. hourly or daily).
* It invokes FastAPI HTTP endpoints via standard REST webhooks.
* It **never** contains direct database queries, SQL connections, deduplication rules, or scoring math.

---

## 2. End-to-End Orchestration Workflow

```mermaid
sequenceDiagram
    participant CRON as n8n Cron
    participant N8N as n8n Orchestrator
    participant API as FastAPI Backend
    participant DB as PostgreSQL
    participant TG as Telegram

    CRON->>N8N: Scheduled Execution
    N8N->>API: GET /api/sources?active=true
    API-->>N8N: List of active sources
    loop For each source
        N8N->>API: POST /api/sources/{id}/ingest
        API-->>N8N: Ingestion results (created, duplicates)
    end
    N8N->>API: POST /api/matching/run
    API-->>N8N: Qualified matches
    N8N->>API: POST /api/notifications/process
    API->>TG: Dispatch alerts
    API-->>N8N: Notifications sent status
```

