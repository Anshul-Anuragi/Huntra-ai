# Opportunity Radar — Stage-2 AI Semantic Evaluation Layer

## 1. Purpose & Core Philosophy

Stage 1 answers:
> **Does the opportunity match the user's explicit preferences?**

Stage 2 answers:
> **How semantically relevant, practically aligned, and actionable is this already-qualified opportunity for this user?**

Stage 2 acts strictly as an **enrichment layer**.
* **Hard Constraint**: AI evaluates **only** candidate opportunities where `stage_2_eligible == True` (i.e. `total_score >= minimum_match_score`, default: 70).
* **Non-Overriding**: AI evaluation cannot override Stage-1 hard constraints or make an ineligible opportunity eligible.

---

## 2. Provider Abstraction

The AI evaluation engine is built on a clean provider interface (`BaseAIProvider`):

```text
MatchingService
      │
      ▼
AIService (Data sanitization & Failure isolation)
      │
      ▼
BaseAIProvider (Interface)
      ├── GeminiProvider (Google Gemini API via async httpx JSON mode)
      └── MockAIProvider (Deterministic mock provider for automated tests)
```

* **No direct coupling**: The matching engine never depends directly on vendor-specific SDKs.
* **Minimal dependencies**: Uses standard asynchronous HTTP (`httpx`) with structured JSON mode.

---

## 3. Structured Output Schema

The AI service enforces a strict, validated Pydantic model (`Stage2AIEvaluation`):

```json
{
  "relevance_score": 87,
  "recommendation": "strong_match",
  "confidence": 0.91,
  "matched_requirements": [
    "Python",
    "Machine Learning",
    "PyTorch"
  ],
  "missing_requirements": [
    "TensorFlow"
  ],
  "key_reasons": [
    "Strong alignment with the target ML engineering role",
    "Matches the preferred internship experience level"
  ],
  "concerns": [
    "TensorFlow is not explicitly mentioned"
  ],
  "application_urgency": "medium"
}
```

### Schema Constraints:
* `relevance_score`: Integer strictly bounded between `0` and `100`.
* `recommendation`: One of `["strong_match", "good_match", "borderline", "not_recommended"]`.
* `confidence`: Float strictly bounded between `0.0` and `1.0`.
* `application_urgency`: One of `["low", "medium", "high", "unknown"]`.

---

## 4. Failure Isolation & Resilience

* **Zero Matching Disruptions**: If an LLM provider times out, returns HTTP 429, fails authentication, or returns malformed output, `AIService` catches the error, logs a warning, and returns `stage2_ai_evaluation: null`.
* **Stage-1 Preserved**: The opportunity remains qualified for notification if its Stage-1 score met the threshold.
* **Timeouts**: Per-call timeout configured via `AI_TIMEOUT_SECONDS` (default: 10.0s).

---

## 5. API Invocation

* Endpoint: `POST /api/matching/users/{user_id}`
* Query Parameter: `include_ai` (boolean, default: `false`).
* Default behavior (`include_ai=false`): Zero LLM calls are made, keeping routine matching 100% free and instantaneous.
* Explicit evaluation (`include_ai=true`): Runs Stage-1, gates on `stage_2_eligible`, and enriches qualifying matches with Stage-2 AI evaluations.

---

## 6. Environment Configuration

```env
# Stage-2 AI Configuration
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-1.5-flash
AI_PROVIDER=gemini
AI_TIMEOUT_SECONDS=10.0
```
