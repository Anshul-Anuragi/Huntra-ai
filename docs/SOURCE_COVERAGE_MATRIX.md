# Opportunity Radar — Source Coverage Matrix & Integration Feasibility

**Phase:** 8.5 — Source Catalog + Coverage + Feasibility Audit  
**Mode:** Read / Analyze / Document Only (Architecture Freeze Preserved)  
**Guiding Principle:** *Maximum unique opportunity coverage with minimum maintenance, API, and duplicate cost.*  

---

## 1. Prioritization Framework

Prioritization is determined through objective engineering and product metrics:

* **P0 (Immediate Core Expansion)**:
  * High relevance to candidate's target roles (Software Engineering, Machine Learning, Data Science, Internships).
  * Official machine-readable access (public JSON API or documented ATS API) with zero or standard authentication.
  * Low to moderate integration complexity; reusable across multiple employers.
  * 100% incremental coverage (zero overlap with existing Brabble or Hack Club adapters).
* **P1 (High-Value Secondary Expansion)**:
  * Strong opportunity quality (top-tier contests, fellowships, enterprise careers).
  * Feasible integration (standard CXS JSON, official RSS/XML feed, or public API requiring free developer key).
  * Moderate integration complexity.
* **P2 (Selective / Lower ROI Expansion)**:
  * Useful niche listings (Govt portals, specific seasonal programs like SIH, semi-proprietary APIs).
  * Higher integration complexity or lower update frequency.
* **P3 (Rejected / Prohibited from Custom Implementation)**:
  * Direct scrapers for platforms **already covered by Brabble** (Unstop, Devfolio, Devpost, HackerEarth).
  * Direct scrapers for platforms with aggressive anti-bot protections and legal liabilities (LinkedIn, Naukri, Indeed, Wellfound).
  * Non-opportunity or personal bookmarks.

---

## 2. Master Source Coverage Matrix

| Source Platform / Ecosystem | Category | Existing Coverage | Incremental New Coverage | Integration Method | Auth Required | Priority | Duplicate Risk | Recommendation |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Job Opportunities API** | A | Ingested in Phase 4 (273 jobs, 27 internships) | Baseline tech listings | Public REST API | None (Single page) / Free Key | **Active** | None | Maintain existing adapter |
| **Hack Club** | C | Ingested in Phase 8 (16 upcoming hackathons) | Collegiate/high-school hackathons | Official REST API | None | **Active** | None | Maintain existing adapter |
| **Brabble** | C / D / B | Seeded in Phase 8 | Unstop, Devfolio, Devpost, MLH, HackerEarth | Official REST API | API Key (`X-API-Key`) | **Active** | Low (Internal dedup) | Primary aggregator for hackathons & competitions |
| **TheirStack** | A | Seeded in Phase 8 | Niche tech-stack filtered jobs | Official REST API | Bearer Key (Free tier) | **Active** | Low | Quota-conscious job search (limit=5) |
| **RemoteOK** | E | Ingested in Phase 9 (99 remote jobs) | High-signal global remote developer & ML jobs | Official JSON API (`/api`) | None (User-Agent only) | **Active (Phase 9)** | None | Implemented in Phase 9: High ROI, zero auth, rich tech tags |
| **Remotive** | E | Ingested in Phase 9 (13 remote jobs) | Curated remote software, QA, and data roles | Official REST API (`/api/remote-jobs`) | None | **Active (Phase 9)** | Low | Implemented in Phase 9: Clean JSON, zero auth, worldwide coverage |
| **Greenhouse ATS Adapter** | F | Ingested in Phase 9 (Coinbase: 217 listings) | Direct company listings (Coinbase, Twilio, Samsara, Tower Research, DRW) | Official Board API (`/v1/boards/{token}/jobs`) | None | **Active (Phase 9)** | Low | Implemented in Phase 9: 1 reusable adapter unlocks dozens of tech companies |
| **Lever ATS Adapter** | F | Ingested in Phase 9 (FamPay: 14 listings) | Direct startup/fintech listings (FamPay, AI startups) | Official Postings API (`/v0/postings/{company}`) | None | **Active (Phase 9)** | Low | Implemented in Phase 9: 1 reusable adapter unlocks all Lever-hosted startups |
| **Ashby ATS Adapter** | F | None | Direct listings from top AI startups (Perplexity, Cursor, Anthropic ecosystem) | Public Job Board API (`/posting-api/job-board/{org}`) | None | **P1** | Low | **Implement in Phase 9: High value for AI/ML engineering roles** |
| **Topcoder** | D | None | Competitive programming, algorithmic challenges, cash prizes | Official REST API (`/v5/challenges`) | None | **P1** | None | **Implement in Phase 9: Real-time challenge tracking** |
| **Workday CXS Adapter** | F | None | Enterprise tech giants (Broadcom, Cisco, Adobe, Walmart, Optiver) | Standard CXS JSON (`/wday/cxs/{tenant}/{site}/jobs`) | None | **P1** | Low | **Implement in Phase 9: High volume enterprise jobs** |
| **Working Nomads** | E | None | Curated remote tech listings | Official RSS Feed (`/jobs/rss`) | None | **P1** | Low | Safe XML feed integration |
| **Google Summer of Code (GSoC)** | H | None | Open-source developer stipends & fellowships | Official Program Feed / JSON | None | **P1** | None | Seasonal annual developer program |
| **Kaggle Competitions** | D | None | Machine Learning & Data Science competitions | Official Kaggle API / CLI | API Token (`kaggle.json`) | **P1** | None | High value for ML candidate, requires token setup |
| **Amazon Jobs JSON** | F | None | Direct global Amazon & AWS tech listings | Public Search JSON (`/en/search.json`) | None | **P2** | Low | High value company, proprietary endpoint |
| **Smart India Hackathon (SIH)** | C | None | Flagship national hackathon | Static Web / Manual Feed | None | **P2** | Low | Annual event; low-frequency ingestion or manual entry |
| **National Career Service (India)** | G | None | Central Govt & Public sector vacancies | Portal scrape / RSS | None | **P2** | None | Public sector jobs, complex formatting |
| **Peerlist** | A | None | Modern developer builder opportunities | GraphQL / Internal REST | Session / None | **P2** | Low | Good community signal, no official developer API |
| **Unstop (Direct Scraper)** | C / D / B | Covered by Brabble | Redundant | HTML Scraper | N/A | **P3** | **CRITICAL (100% duplicate)** | **REJECTED: Use Brabble. Do not build direct scraper.** |
| **Devfolio (Direct Scraper)** | C | Covered by Brabble | Redundant | HTML Scraper | N/A | **P3** | **CRITICAL (100% duplicate)** | **REJECTED: Use Brabble. Do not build direct scraper.** |
| **Devpost (Direct Scraper)** | C | Covered by Brabble | Redundant | HTML Scraper | N/A | **P3** | **CRITICAL (100% duplicate)** | **REJECTED: Use Brabble. Do not build direct scraper.** |
| **HackerEarth (Direct Scraper)** | C / D | Covered by Brabble | Redundant | HTML Scraper | N/A | **P3** | **CRITICAL (100% duplicate)** | **REJECTED: Use Brabble. Do not build direct scraper.** |
| **LinkedIn Jobs** | A | Covered by aggregators | Duplicate tech jobs | HTML Scraper | N/A | **P3** | **High** | **REJECTED: Aggressive anti-bot, ToS violation, legal liability** |
| **Naukri.com** | A | Covered by aggregators | General Indian jobs | HTML Scraper | N/A | **P3** | **High** | **REJECTED: Akamai bot protection, fragile DOM** |
| **Indeed / Foundit / Shine** | A | Covered by aggregators | General job portal feeds | HTML Scraper | N/A | **P3** | **High** | **REJECTED: Deprecated public APIs, high spam ratio** |
| **Wellfound (AngelList)** | E | None | Startup tech jobs | Cloudflare Scraper | N/A | **P3** | Moderate | **REJECTED: Cloudflare blocking; requires paid recruiting API** |
| **Internshala (Direct Scraper)** | B | Partially in Brabble | Student internships | HTML Scraper | N/A | **P3** | Moderate | **REJECTED: Anti-bot; rely on Brabble/Aggregators** |

---

## 3. High-Value Integration Feasibility Deep Dive

For all sources designated **P0** and **P1**, integration feasibility has been verified against their actual machine-readable contracts:

| Target Source | Verified Endpoint | Method | Auth | Rate Limit | Pagination | Canonical Fields Available | Freshness | Feasible? |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- | :---: | :---: |
| **RemoteOK** | `https://remoteok.com/api` | GET | None | ~1 req/min (HTTP 429 if abused) | Full batch in single call (~100 items) | `id`, `position`, `company`, `description`, `url`, `location`, `tags`, `salary_min`, `salary_max`, `date` | Real-time (Hourly) | **YES (P0)** |
| **Remotive** | `https://remotive.com/api/remote-jobs` | GET | None | 4 req/sec | Limit / Category filter | `id`, `title`, `company_name`, `description`, `url`, `candidate_required_location`, `tags`, `salary`, `publication_date` | Real-time | **YES (P0)** |
| **Greenhouse ATS** | `https://boards-api.greenhouse.io/v1/boards/{token}/jobs` | GET | None | Generous (10 req/sec) | Single batch per board | `id`, `title`, `location.name`, `absolute_url`, `content` (HTML), `updated_at`, `departments` | Real-time | **YES (P0)** |
| **Lever ATS** | `https://api.lever.co/v0/postings/{company}?mode=json` | GET | None | Generous | Single batch per company | `id`, `text`, `descriptionPlain`, `applyUrl`, `categories.location`, `categories.commitment`, `createdAt` | Real-time | **YES (P0)** |
| **Ashby ATS** | `https://api.ashbyhq.com/posting-api/job-board/{org}` | GET | None | Generous | Single batch per org | `id`, `title`, `location`, `department`, `jobUrl`, `publishedAt`, `descriptionHtml` | Real-time | **YES (P1)** |
| **Topcoder** | `https://api.topcoder.com/v5/challenges` | GET | None | Standard REST | `page`, `perPage` | `id`, `name`, `type`, `track`, `prizeSets`, `registrationStartDate`, `submissionEndDate`, `skills` | Daily | **YES (P1)** |
| **Workday CXS** | `https://{tenant}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs` | POST | None | Moderate | `offset`, `limit` (max 20) | `bulletFields`, `title`, `locationsText`, `postedOn`, `externalPath` | Daily | **YES (P1)** |
| **Working Nomads** | `https://www.workingnomads.com/jobs/rss` | GET | None | Standard RSS | Latest 50 items | `guid`, `title`, `company`, `link`, `description`, `pubDate`, `category` | Daily | **YES (P1)** |

---

## 4. Reusable ATS Architecture Pattern

Building custom adapters per company is an anti-pattern. Instead, Opportunity Radar leverages reusable ATS adapter engines:

```mermaid
flowchart TD
    subgraph Sources [Database Sources Table]
        S1["Coinbase (Greenhouse)"]
        S2["Twilio (Greenhouse)"]
        S3["Tower Research (Greenhouse)"]
        S4["FamPay (Lever)"]
    end

    subgraph Registry [Adapter Registry]
        REG{"resolve_adapter(source)"}
    end

    subgraph ReusableAdapters [Reusable ATS Engine Layer]
        GH["GreenhouseAdapter<br/>(boards-api.greenhouse.io)"]
        LEV["LeverAdapter<br/>(api.lever.co)"]
    end

    S1 --> REG
    S2 --> REG
    S3 --> REG
    S4 --> REG

    REG -->|Base URL has greenhouse.io| GH
    REG -->|Base URL has lever.co| LEV

    GH --> DEDUP["4-Tier Deduplication Pipeline"]
    LEV --> DEDUP
    DEDUP --> DB[("PostgreSQL Database")]
```

### Why this pattern is superior:
1. **Zero Schema Alterations Needed**: Each company is simply registered in the existing `sources` table with its official board URL (e.g. `base_url = 'https://boards-api.greenhouse.io/v1/boards/coinbase'`).
2. **Zero Custom Scrapers**: We write `GreenhouseAdapter` once. Adding 20 new tech companies requires only inserting 20 rows into the database without writing a single line of Python code.
3. **Zero Maintenance Fragility**: Uses official documented REST JSON endpoints instead of parsing HTML with CSS selectors.

---

## 5. Architectural & Database Impact Assessment

### 5.1 Current Schema Compatibility
The current PostgreSQL 16 schema (`sources`, `opportunities`, `opportunity_skills`, `user_preferences`, `notifications`) is **100% sufficient** for implementing all **P0** sources:
* `RemoteOK`: Maps cleanly into `job_portal`, `remote=True`, salary extraction, skill tagging.
* `Remotive`: Maps cleanly into `job_portal`, `remote=True`.
* `GreenhouseAdapter`: Maps into `company_career` with company name extracted from board token.
* `LeverAdapter`: Maps into `company_career`.

> [!NOTE]
> **No database migration or schema alteration is required to implement Phase 9 (P0 sources).**

### 5.2 Proposed Future Schema Evolution (Post-P0 / Phase 10)
If we later require per-source credential storage, dynamic rate-limiting thresholds, or persistent cursor pagination for high-volume enterprise sources:

```sql
-- Future Alembic Migration (Documented only, NOT created in this phase)
ALTER TABLE sources ADD COLUMN IF NOT EXISTS config JSONB DEFAULT '{}';
ALTER TABLE sources ADD COLUMN IF NOT EXISTS health_status VARCHAR(30) DEFAULT 'healthy';
ALTER TABLE sources ADD COLUMN IF NOT EXISTS last_error_message TEXT;
ALTER TABLE sources ADD COLUMN IF NOT EXISTS error_count INTEGER DEFAULT 0;
```

---

## 6. Source Health & Telemetry Model

Currently, health status is returned in the ephemeral `IngestionSummary` response (`fetched`, `valid`, `created`, `updated`, `skipped`, `failed`, `message`).

For production robustness, we recommend transitioning to a persistent 5-state lifecycle in a future phase:
1. **`healthy`**: Last ingestion succeeded with `failed == 0`.
2. **`degraded`**: Ingestion succeeded partially (`valid > 0`), but encountered some item parsing errors.
3. **`rate_limited`**: Source returned HTTP 429; adapter automatically backs off and notifies n8n.
4. **`auth_failed`**: Source returned HTTP 401/403 (invalid API key or expired token).
5. **`unreachable`**: DNS failure or HTTP 5xx network timeout.

---

## 7. AI Agent Source-Awareness Evolution

The AI Agent (`OpportunityAgent`) was upgraded in Phase 8 to display originating `source_name` and `platform` badges. For future phases:

1. **Maintain Source-Agnostic Core**: The agent must never contain hardcoded per-source logic or source-specific subagents. All intelligence flows through standard application tools (`search_opportunities`, `get_opportunity_matches`).
2. **Source-Aware Filtering Tool**: Extend `search_opportunities` tool to accept optional `source_type` (`company_career`, `hackathon`, `remote_job`) and `source_name` parameters. This directly supports user intents like:
   * *"Show me remote developer jobs from RemoteOK."*
   * *"Find hackathons from Brabble or Hack Club."*
   * *"Show opportunities directly on company career pages."*
3. **Source Yield Summary**: Allow the agent to report source effectiveness in executive summaries (e.g. *"Evaluated 12 opportunities across RemoteOK (6), Coinbase (2), and Hack Club (4)"*).

---

## 8. Summary of Engineering Recommendations

1. **Next Implementation Phase (Phase 9)**:
   * Implement **RemoteOK** (`RemoteOkAdapter` via official JSON API).
   * Implement **Remotive** (`RemotiveAdapter` via official JSON API).
   * Implement **Greenhouse** (`GreenhouseAdapter` reusable across Coinbase, Twilio, Samsara, Tower Research, DRW).
   * Implement **Lever** (`LeverAdapter` reusable across FamPay and tech startups).
2. **Strictly Avoid**:
   * Do NOT write direct scrapers for Unstop, Devfolio, Devpost, or HackerEarth (rely 100% on Brabble to prevent catastrophic duplicate alerts).
   * Do NOT scrape LinkedIn, Naukri, or Indeed (anti-bot, legal, and IP blocking risk).
   * Do NOT perform premature database migrations or add Redis/Celery/Kafka.
