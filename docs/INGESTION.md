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

---

## 5. Implemented Source Adapter: RemoteOK

* **Source Name**: RemoteOK
* **Base URL**: `https://remoteok.com/api`
* **Adapter Class**: [`RemoteOKAdapter`](file:///home/anshulanuragi/Playground/Project/opportunity-radar/backend/app/ingestion/adapters/remoteok.py)
* **Design & Contract**:
  * Consumes official public JSON endpoint at `https://remoteok.com/api`.
  * Sends descriptive User-Agent (`OpportunityRadar/1.0 (Opportunity Discovery Agent)`).
  * Automatically filters legal disclaimer dictionaries (index 0 / missing `id`).
  * Normalizes tags, extracts salary min/max, strips HTML tags from markdown/description.
  * Explicitly flags `remote=True`.
  * External ID format: `str(raw_id)`.

---

## 6. Implemented Source Adapter: Remotive

* **Source Name**: Remotive
* **Base URL**: `https://remotive.com/api/remote-jobs`
* **Adapter Class**: [`RemotiveAdapter`](file:///home/anshulanuragi/Playground/Project/opportunity-radar/backend/app/ingestion/adapters/remotive.py)
* **Design & Contract**:
  * Consumes official public REST endpoint at `https://remotive.com/api/remote-jobs?limit=50`.
  * Parses salary strings into numeric ranges when present.
  * Extracts skills from tags and job category.
  * Strips HTML tags from rich job descriptions.
  * Explicitly flags `remote=True`.
  * External ID format: `str(raw_id)`.

---

## 7. Implemented Source Adapter: Greenhouse ATS (Reusable)

* **Source Name**: Greenhouse ATS Engine (Configurable per company)
* **Base URL Pattern**: `https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true`
* **Adapter Class**: [`GreenhouseAdapter`](file:///home/anshulanuragi/Playground/Project/opportunity-radar/backend/app/ingestion/adapters/greenhouse.py)
* **Design & Contract**:
  * Fully reusable across **any company** using Greenhouse ATS (Coinbase, Twilio, Samsara, Tower Research, DRW, etc.).
  * Extracts `board_token` from URL path or token string (e.g., `coinbase` from `https://boards-api.greenhouse.io/v1/boards/coinbase`).
  * Passes `content=true` query parameter to retrieve complete job descriptions.
  * Parses departments and offices into searchable skill tags and location metadata.
  * Cleans HTML markup into readable plain text.
  * Detects remote roles from location and department strings.
  * External ID format: `gh-{board_token}-{raw_id}` (guaranteed globally unique across all companies).

---

## 8. Implemented Source Adapter: Lever ATS (Reusable)

* **Source Name**: Lever ATS Engine (Configurable per company)
* **Base URL Pattern**: `https://api.lever.co/v0/postings/{company}?mode=json`
* **Adapter Class**: [`LeverAdapter`](file:///home/anshulanuragi/Playground/Project/opportunity-radar/backend/app/ingestion/adapters/lever.py)
* **Design & Contract**:
  * Fully reusable across **any startup or enterprise** using Lever ATS (FamPay, etc.).
  * Extracts `company_id` from URL path or company slug (e.g., `fampay` from `https://api.lever.co/v0/postings/fampay`).
  * Passes `mode=json` query parameter.
  * Parses structured responsibilities, requirements, and categories (team, commitment, workplaceType).
  * Automatically detects remote roles when `workplaceType == "remote"`.
  * Converts epoch timestamps (`createdAt` in ms) into naive UTC timestamps for PostgreSQL.
  * External ID format: `lever-{company_id}-{raw_id}` (guaranteed globally unique across all companies).

---

## 9. Master Adapter Registry & Source Routing

All source adapters are registered and dynamically resolved in [`backend/app/ingestion/adapters/registry.py`](file:///home/anshulanuragi/Playground/Project/opportunity-radar/backend/app/ingestion/adapters/registry.py):

| Adapter Key | Matching Rule / Pattern | Adapter Class | Description |
| :--- | :--- | :--- | :--- |
| `remoteok` | `remoteok.com` | `RemoteOKAdapter` | Global remote jobs |
| `remotive` | `remotive.com` | `RemotiveAdapter` | Curated remote tech jobs |
| `greenhouse` | `greenhouse.io` | `GreenhouseAdapter` | Reusable ATS for Greenhouse companies |
| `lever` | `lever.co` | `LeverAdapter` | Reusable ATS for Lever companies |
| `brabble` | `brabble.ai` | `BrabbleAdapter` | Aggregator for hackathons & competitions |
| `hack_club` | `hackclub.com` | `HackClubAdapter` | Global student hackathons |
| `theirstack` | `theirstack.com` | `TheirStackAdapter` | Tech-stack targeted jobs |
| `job_opportunities` | Default fallback | `JobOpportunitiesApiAdapter` | Default fallback REST API |

