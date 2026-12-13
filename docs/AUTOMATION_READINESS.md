# Opportunity Radar — Automation Readiness Audit (n8n & Pipeline)

**Phase:** 10 — Source Coverage + Automation Readiness Audit  
**Mode:** Read / Analyze / Document Only (Architecture Freeze Preserved)  
**Target:** Continuous autonomous discovery without human intervention  

---

## 1. Executive Summary

Opportunity Radar's core value proposition is:
> *"You should not need to manually visit every job, internship, hackathon, and company-career website."*

To deliver on this promise, the end-to-end pipeline must execute reliably on a schedule without silent failures, unbounded execution loops, or brittle failure stops.

This audit evaluates the automation readiness of the orchestration pipeline across **n8n v2.36.8**, the **FastAPI backend**, and **PostgreSQL 16**.

---

## 2. Current Pipeline Architecture & Execution Flow

The workflow is defined in [`n8n/opportunity_radar_pipeline.json`](file:///home/anshulanuragi/Playground/Project/opportunity-radar/n8n/opportunity_radar_pipeline.json):

```mermaid
flowchart TD
    T1["Schedule Trigger<br/>(Every 6 Hours)"] --> S["Get Active Sources<br/>GET /api/sources?active=true"]
    T2["Manual Trigger<br/>(On Demand)"] --> S
    
    S -->|"List of Active Sources [N]"| ING["Trigger Source Ingestion<br/>POST /api/sources/{id}/ingest"]
    ING -->|"Ingestion Summaries [N]"| USR["Get Users<br/>GET /api/users"]
    USR -->|"User List [M]"| MAT["Run Matching & AI Evaluation<br/>POST /api/matching/users/{id}?include_ai=true"]
    MAT -->|"Match Summaries [M]"| NOT["Dispatch Notifications<br/>POST /api/notifications/dispatch?user_id={id}&channel=telegram"]
```

---

## 3. Verified HTTP Contracts

| Step | Node Name | Method | FastAPI Route | Parameters / Payload | Verified Status |
| :---: | :--- | :---: | :--- | :--- | :---: |
| 1 | **Get Active Sources** | `GET` | `/api/sources?active=true` | None | **VERIFIED (HTTP 200)** |
| 2 | **Trigger Source Ingestion** | `POST` | `/api/sources/{id}/ingest` | Path: `source_id` | **VERIFIED (HTTP 200)** |
| 3 | **Get Users** | `GET` | `/api/users` | None | **VERIFIED (HTTP 200)** |
| 4 | **Run Matching & AI** | `POST` | `/api/matching/users/{id}` | Path: `user_id`, Query: `include_ai=true` | **VERIFIED (HTTP 200)** |
| 5 | **Dispatch Notifications**| `POST` | `/api/notifications/dispatch` | Query: `user_id`, `channel=telegram` | **VERIFIED (HTTP 200)** |

---

## 4. Critical Automation Gaps & Vulnerabilities

### Gap 1: Fail-Stop Vulnerability (Single Point of Failure in Loop)
* **Current Behavior**: `Trigger Source Ingestion` loops over all active sources. If **one single source** returns HTTP 429 (e.g. RemoteOK rate limit), HTTP 502 (external downtime), or times out, n8n aborts the entire execution.
* **Impact**: Subsequent active sources are never ingested, and matching and notifications are completely skipped for that 6-hour cycle.
* **Remediation**: Set `onError: "continueRegularOutput"` on the `Trigger Source Ingestion` HTTP Request node.

### Gap 2: The Fan-Out Execution Multiplier Bug
* **Current Behavior**:
  * `Get Active Sources` emits $N$ items (e.g. 8 active sources).
  * `Trigger Source Ingestion` outputs $N$ ingestion summary items.
  * In n8n, connecting `Trigger Source Ingestion` directly to `Get Users` causes `Get Users` to execute **$N$ times** (once per source)!
  * For each of those $N$ executions, `Run Matching` executes $M$ times (where $M$ is number of users), resulting in $N \times M$ matching runs!
* **Impact**: Massive redundant compute, repetitive duplicate matching calls, and unnecessary load on PostgreSQL.
* **Remediation**: Insert a Code node or Summarize node between Ingestion and `Get Users` that aggregates all ingestion results into a single completion event (`executeOnce: true`).

### Gap 3: Synchronous AI Bottleneck in Matching Loop
* **Current Behavior**: `POST /api/matching/users/{id}?include_ai=true` runs Stage-1 heuristic matching across all 600+ opportunities and executes sequential Google Gemini AI evaluations for every opportunity scoring $\ge 70$.
* **Impact**: If 10 opportunities qualify, AI evaluation takes $10 \times 1.5\text{s} = 15\text{s}$. If 30 qualify, it takes 45+ seconds, exceeding default n8n HTTP timeout (30s) and causing false pipeline failures.
* **Remediation**: In n8n scheduled runs, either:
  1. Increase n8n HTTP timeout to 120s.
  2. Or cap the top qualifying AI evaluation limit to top 5 candidates during scheduled runs.

### Gap 4: Missing Execution Health Telemetry
* **Current Behavior**: n8n execution history exists only inside the n8n container SQLite database. The FastAPI backend and Next.js frontend have zero visibility into whether n8n is running, paused, or failing.
* **Remediation**: In a future phase, add a lightweight webhook callback `POST /api/telemetry/pipeline-heartbeat` at the end of the n8n workflow.

---

## 5. Summary of Automation Readiness Score

| Dimension | Readiness Rating | Status | Notes |
| :--- | :---: | :---: | :--- |
| **API Contract Stability** | **100%** | **READY** | All 5 REST endpoints verified and tested |
| **Idempotent Delivery** | **100%** | **READY** | Telegram notifications and DB ingestion strictly deduplicated |
| **Credential Safety** | **100%** | **READY** | Zero secrets in workflow JSON; uses Docker environment variables |
| **Failure Isolation** | **40%** | **NEEDS FIX** | One failing source aborts entire n8n execution |
| **Workflow Efficiency** | **50%** | **NEEDS FIX** | $N \times M$ fan-out execution multiplier needs Code barrier |
| **Timeout Resilience** | **60%** | **MODERATE** | Large batch AI evaluations risk HTTP 30s timeout |

**Overall Automation Readiness: 75% (Functional, but requires n8n node resilience tuning before unattended 24/7 deployment).**

