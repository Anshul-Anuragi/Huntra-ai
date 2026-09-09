# Opportunity Radar — Ingestion Architecture & Source Adapters

## 1. Pipeline Overview

The ingestion engine is pluggable and modular. Each external source is represented by a dedicated adapter that subclasses `BaseSourceAdapter` and returns a list of raw listing dictionaries, which are then normalized into `CanonicalOpportunity` instances.

```mermaid
flowchart TD
    A[Trigger Ingestion: Source ID] --> B[Source Adapter: fetch]
    B --> C[Source Adapter: parse]
    C --> D[Normalizer: normalize_job_opportunities_api_item]
    D --> E[Canonical Opportunity Collection]
    E --> F[Validation Layer (Pydantic)]
    F --> G[Deduplication Check: 4 Levels]
    G --> H[PostgreSQL Upsert: opportunities & opportunity_skills]
    H --> I[Update sources.last_checked_at]
    I --> J[Return IngestionSummary Telemetry]
```

---

## 2. Ingestion Metrics Contract (`IngestionSummary`)

Every ingestion run returns structured telemetry:
* `source_id`: UUID
* `source_name`: String display name
* `fetched`: Total items retrieved from the external source
* `valid`: Items passing Pydantic canonical validation
* `created`: New opportunities inserted into PostgreSQL
* `updated`: Existing opportunities updated with newer fields
* `skipped`: Identical opportunities safely skipped (deduplication)
* `failed`: Items rejected due to unrecoverable errors
* `duration_ms`: Total execution time in milliseconds
* `message`: Human-readable outcome summary

---

## 3. Base Source Adapter Contract

Located at [`backend/app/ingestion/base.py`](file:///home/anshulanuragi/Playground/Project/opportunity-radar/backend/app/ingestion/base.py):

```python
class BaseSourceAdapter(ABC):
    def __init__(self, source_id: UUID, base_url: str):
        self.source_id = source_id
        self.base_url = base_url.rstrip("/")

    @abstractmethod
    async def fetch(self) -> Any:
        pass

    @abstractmethod
    def parse(self, raw_data: Any) -> List[dict]:
        pass

    async def run(self) -> List[dict]:
        raw_payload = await self.fetch()
        return self.parse(raw_payload)
```

---

## 4. Implemented Source Adapter: Job Opportunities API

* **Source Name**: Job Opportunities API
* **Base URL**: `https://api.jobopportunitiesapi.org`
* **Primary Endpoint**: `GET /public/jobs`
* **Adapter Class**: [`JobOpportunitiesApiAdapter`](file:///home/anshulanuragi/Playground/Project/opportunity-radar/backend/app/ingestion/adapters/job_opportunities_api.py)
* **Features**:
  * Async HTTP client via `httpx` with 15s timeout and automatic redirects.
  * Network error isolation preventing ingestion pipeline crashes.
  * Deterministic opportunity type inference (`internship`, `hackathon`, `competition`, `job`).
  * Normalization into Canonical schema with tracking URL parameter removal.
  * 4-tier deduplication against PostgreSQL.

### Known Source Limitations:
* Keyless public queries return the latest active page of listings (up to 25 items per request).
* Extended pagination beyond page 1 requires an API key, but the primary single-page public endpoint operates without credentials.
