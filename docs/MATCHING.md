# Opportunity Radar — Matching Engine Architecture

## 1. Two-Stage Matching Philosophy

Opportunity Radar uses a cost-effective, high-precision two-stage matching model:

```mermaid
flowchart TD
    O[New Opportunity] --> S1[Stage 1: Deterministic Matcher]
    U[User Preferences] --> S1
    S1 --> Decision{Rule Score >= Threshold?}
    Decision -- No (< 70) --> Discard[Stored as Unmatched]
    Decision -- Yes (>= 70) --> S2[Stage 2: AI Semantic Evaluator]
    S2 --> Output[AI Analysis & Urgency]
    Output --> Notify[Qualified for Notification Dispatch]
```

---

## 2. Stage 1: Deterministic Scoring Formula

Score is computed on a scale from $0$ to $100$:

$$\text{Final Score} = 0.50 \cdot S_{\text{skills}} + 0.20 \cdot S_{\text{role}} + 0.15 \cdot S_{\text{loc}} + 0.10 \cdot S_{\text{exp}} + 0.05 \cdot S_{\text{type}}$$

| Factor | Weight | Evaluation Logic |
| :--- | :--- | :--- |
| **Skills** | **50%** | Overlap between opportunity required skills and user's target skills + keyword matches in text. |
| **Target Role** | **20%** | Normalized token similarity between opportunity title and user's `target_roles`. |
| **Location / Remote** | **15%** | $1.0$ if user accepts remote and opportunity is remote, or city in `preferred_locations`. |
| **Experience Level** | **10%** | Match between opportunity level and user's `experience_levels` (e.g. `intern`, `entry`). |
| **Opportunity Type** | **5%** | Match between opportunity category and user's `opportunity_types` (e.g. `job`, `internship`). |

---

## 3. Thresholding & Qualification

* Default threshold: `user_preferences.minimum_match_score` (default: 70).
* Opportunities with `score < threshold` are saved in the database but **not** forwarded to the LLM or notification engine.

