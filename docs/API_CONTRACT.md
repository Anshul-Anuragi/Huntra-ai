# Opportunity Radar — REST API Contract

Base URL: `http://localhost:8000`

---

## 1. Health & System Status

### `GET /api/health`
* **Purpose**: System liveness check, validating FastAPI and PostgreSQL connectivity.
* **Request**: None
* **Response (200 OK)**:
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2026-09-08T12:00:00Z",
  "version": "0.1.0"
}
```
* **Database Operations**: `SELECT 1;` execution.

---

## 2. Sources Management

### `GET /api/sources`
* **Purpose**: List all configured opportunity sources.
* **Query Parameters**:
  * `active` (boolean, optional): Filter by active status.
  * `type` (string, optional): Filter by source type (`job_portal`, `company_career`, `hackathon`, etc.).
* **Response (200 OK)**:
```json
[
  {
    "id": "c944bf12-e86b-4f05-b485-785b46f7fd6b",
    "name": "Test Job Portal",
    "type": "job_portal",
    "base_url": "https://example.com/jobs",
    "active": true,
    "last_checked_at": "2026-09-08T11:00:00Z",
    "created_at": "2026-08-29T19:02:00.281818Z",
    "updated_at": "2026-08-29T19:02:00.281818Z"
  }
]
```

---

### `POST /api/sources`
* **Purpose**: Register a new source.
* **Request Body**:
```json
{
  "name": "Arbeitnow Tech Jobs",
  "type": "job_portal",
  "base_url": "https://www.arbeitnow.com/api/job-board-api",
  "active": true
}
```
* **Response (201 Created)**: Returns the newly created source object with generated `id`.
* **Database Operations**: `INSERT INTO sources (...) VALUES (...);`

---

### `GET /api/sources/{id}`
* **Purpose**: Fetch a single source by UUID.
* **Response (200 OK / 404 Not Found)**: Source object.

---

### `PATCH /api/sources/{id}`
* **Purpose**: Update source properties (e.g. deactivate, update base URL).
* **Request Body**:
```json
{
  "name": "Arbeitnow Remote Tech",
  "active": false
}
```
* **Response (200 OK / 404 Not Found)**: Updated source object.

---

### `DELETE /api/sources/{id}`
* **Purpose**: Remove a source and cascade delete associated opportunities.
* **Response (204 No Content / 404 Not Found)**: Empty body.
* **Database Operations**: `DELETE FROM sources WHERE id = :id;`

---

### `POST /api/sources/{id}/ingest`
* **Purpose**: Trigger the source adapter to fetch, parse, normalize, and upsert opportunities for a specific source.
* **Request**: None (or optional `{ "force_refresh": false }`)
* **Response (200 OK)**:
```json
{
  "source_id": "c944bf12-e86b-4f05-b485-785b46f7fd6b",
  "fetched_count": 25,
  "inserted_count": 4,
  "updated_count": 1,
  "skipped_duplicate_count": 20,
  "new_opportunity_ids": [
    "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d"
  ]
}
```
* **Database Operations**: Updates `sources.last_checked_at`, inserts into `opportunities` and `opportunity_skills`.

---

## 3. Opportunities Management

### `GET /api/opportunities`
* **Purpose**: List opportunities with flexible filtering and pagination.
* **Query Parameters**:
  * `source_id` (UUID, optional)
  * `opportunity_type` (string, optional: `job`, `internship`, `hackathon`, etc.)
  * `remote` (boolean, optional)
  * `experience_level` (string, optional)
  * `status` (string, default: `active`)
  * `limit` (int, default: 50, max: 100)
  * `offset` (int, default: 0)
* **Response (200 OK)**:
```json
{
  "total": 1,
  "limit": 50,
  "offset": 0,
  "items": [
    {
      "id": "816bda60-5616-46e3-966a-88820ea43f09",
      "source_id": "c944bf12-e86b-4f05-b485-785b46f7fd6b",
      "external_id": "TEST-ML-001",
      "title": "Machine Learning Engineer Intern",
      "company": "Test AI Labs",
      "description": "We are looking for a Machine Learning Engineer Intern...",
      "url": "https://example.com/jobs/TEST-ML-001",
      "opportunity_type": "internship",
      "location": "Bangalore, India",
      "remote": true,
      "experience_level": "intern",
      "application_deadline": "2026-09-28T19:06:23.532170Z",
      "published_at": "2026-08-29T19:06:23.532170Z",
      "salary_min": 30000.00,
      "salary_max": 50000.00,
      "currency": "INR",
      "status": "active",
      "skills": ["Python", "Machine Learning", "PyTorch", "Docker"],
      "created_at": "2026-08-29T19:06:23.532170Z"
    }
  ]
}
```

---

### `GET /api/opportunities/{id}`
* **Purpose**: Fetch complete details for a specific opportunity, including associated skills.
* **Response (200 OK / 404 Not Found)**: Single opportunity object with embedded `skills` list.

---

### `POST /api/opportunities`
* **Purpose**: Directly ingest or upsert a canonical opportunity (used by webhook adapters or external crawlers).
* **Request Body**:
```json
{
  "source_id": "c944bf12-e86b-4f05-b485-785b46f7fd6b",
  "external_id": "JOB-2026-01",
  "title": "Backend Python Developer",
  "company": "FastTech Solutions",
  "description": "Building scalable microservices with FastAPI and PostgreSQL.",
  "url": "https://careers.fasttech.com/jobs/2026-01",
  "opportunity_type": "job",
  "location": "Remote",
  "remote": true,
  "experience_level": "entry",
  "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"]
}
```
* **Response (201 Created / 200 OK if updated)**: Opportunity response with `id` and status `inserted` | `updated` | `duplicate`.

---

## 4. Users & Preferences

### `GET /api/users/{id}`
* **Purpose**: Get user profile information.
* **Response (200 OK / 404 Not Found)**:
```json
{
  "id": "704ff98d-3d04-4a05-9f74-fa9b8a82a214",
  "name": "Ans",
  "email": "ans@test.com",
  "created_at": "2026-08-29T18:00:06.509976Z",
  "updated_at": "2026-08-29T18:00:06.509976Z"
}
```

---

### `GET /api/users/{id}/preferences`
* **Purpose**: Get matching preferences for a given user.
* **Response (200 OK / 404 Not Found)**:
```json
{
  "id": "e2e378af-8b8b-465c-a756-409668d6c3aa",
  "user_id": "704ff98d-3d04-4a05-9f74-fa9b8a82a214",
  "target_roles": ["Machine Learning Engineer", "AI Engineer", "Data Scientist", "Software Engineer"],
  "target_skills": ["Python", "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "SQL", "Docker"],
  "preferred_locations": ["Bangalore", "Hyderabad", "Pune", "Remote"],
  "experience_levels": ["intern", "entry"],
  "opportunity_types": ["job", "internship", "hackathon"],
  "remote_preference": "any",
  "minimum_match_score": 70
}
```

---

### `PUT /api/users/{id}/preferences`
* **Purpose**: Upsert user matching preferences.
* **Request Body**:
```json
{
  "target_roles": ["AI Engineer", "Backend Developer"],
  "target_skills": ["Python", "FastAPI", "PostgreSQL", "PyTorch"],
  "preferred_locations": ["Bangalore", "Remote"],
  "experience_levels": ["entry", "mid"],
  "opportunity_types": ["job", "internship"],
  "remote_preference": "required",
  "minimum_match_score": 75
}
```
* **Response (200 OK)**: Updated preferences object.

---

## 5. Matching & AI Evaluation

### `POST /api/matching/users/{user_id}`
* **Purpose**: Run deterministic matching (Stage 1) and conditional AI evaluation (Stage 2) for a specific user against active opportunities.
* **Query Parameters**:
  * `opportunity_id` (UUID, optional): Match against a specific opportunity instead of all active.
  * `include_ai` (boolean, default: `false`): Trigger Stage 2 AI evaluation for matches meeting `minimum_match_score`.
* **Response (200 OK)**:
```json
{
  "user_id": "704ff98d-3d04-4a05-9f74-fa9b8a82a214",
  "evaluated_count": 1,
  "qualified_matches": [
    {
      "opportunity_id": "816bda60-5616-46e3-966a-88820ea43f09",
      "title": "Machine Learning Engineer Intern",
      "company": "Test AI Labs",
      "stage1_rule_match": {
        "total_score": 92.71,
        "score_breakdown": {
          "role_score": 30.0,
          "skills_score": 25.71,
          "location_score": 15.0,
          "experience_score": 10.0,
          "type_score": 10.0,
          "recency_score": 2.0
        },
        "matched_skills": ["Python", "Machine Learning", "Deep Learning", "PyTorch", "SQL", "Docker"],
        "missing_skills": ["TensorFlow"],
        "role_match": true,
        "location_match": true,
        "experience_match": true,
        "type_match": true,
        "reasons": [
          "Exact role match: 'Machine Learning Engineer' directly matches 'Machine Learning Engineer Intern' (30/30 pts)",
          "Matched 6/7 target skills (25.7/30 pts)",
          "Remote opportunity matches flexible remote preference (15/15 pts)",
          "Experience level 'intern' matches preferences (10/10 pts)",
          "Opportunity type 'internship' matches preferred types ['job', 'internship', 'hackathon'] (10/10 pts)",
          "Published within 2 weeks (10.7d ago: 2/5 pts)"
        ],
        "stage_2_eligible": true
      },
      "stage2_ai_evaluation": {
        "relevance_score": 95,
        "recommendation": "strong_match",
        "confidence": 0.95,
        "matched_requirements": ["Python", "Machine Learning", "PyTorch", "Docker"],
        "missing_requirements": ["TensorFlow"],
        "key_reasons": ["Strong alignment with candidate's ML/AI background; hands-on deep learning and Python stack matches target profile directly."],
        "concerns": [],
        "application_urgency": "high"
      },
      "qualified_for_notification": true
    }
  ]
}
```

---

## 6. Notifications Dispatch

### `GET /api/notifications`
* **Purpose**: List notification audit logs.
* **Query Parameters**:
  * `user_id` (UUID, optional)
  * `status` (string, optional: `pending`, `sent`, `failed`)
  * `channel` (string, optional: `telegram`, `email`, `discord`)
* **Response (200 OK)**: Array of notification log records.

---

### `POST /api/notifications/dispatch`
* **Purpose**: Dispatch pending notifications across their configured channels (e.g. Telegram).
* **Request Body**:
```json
{
  "user_id": "704ff98d-3d04-4a05-9f74-fa9b8a82a214",
  "opportunity_id": "816bda60-5616-46e3-966a-88820ea43f09",
  "channel": "telegram",
  "ai_summary": {
    "relevance_score": 95,
    "recommendation": "STRONG_MATCH",
    "reasoning": "Strong alignment with candidate's ML/AI background...",
    "urgency": "HIGH"
  }
}
```
* **Response (200 OK / 409 Conflict if already sent)**:
```json
{
  "notification_id": "f5e4d3c2-b1a0-9876-5432-10fedcba9876",
  "status": "sent",
  "channel": "telegram",
  "sent_at": "2026-09-08T12:05:00Z"
}
```
* **Database Operations**:
  1. Checks `unique_user_opportunity_channel` constraint.
  2. Inserts row with `status = 'pending'`.
  3. Dispatches payload via `TelegramChannel` adapter.
  4. Updates row to `status = 'sent'` and `sent_at = NOW()`.

