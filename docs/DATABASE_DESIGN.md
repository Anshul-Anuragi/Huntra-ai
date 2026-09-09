# Opportunity Radar — Database Design & Data Integrity

## 1. System of Record & Integrity Philosophy

PostgreSQL 16 serves as the authoritative System of Record. All core application models are strongly typed with explicit constraints, foreign key cascades, and check constraints to prevent invalid states.

---

## 2. Existing Physical Schema (Source of Truth)

```mermaid
erDiagram
    USERS ||--|| USER_PREFERENCES : has
    USERS ||--o{ NOTIFICATIONS : receives
    SOURCES ||--o{ OPPORTUNITIES : provides
    OPPORTUNITIES ||--o{ OPPORTUNITY_SKILLS : requires
    OPPORTUNITIES ||--o{ NOTIFICATIONS : triggers

    USERS {
        uuid id PK
        varchar(100) name
        varchar(255) email UK
        timestamp created_at
        timestamp updated_at
    }

    SOURCES {
        uuid id PK
        varchar(150) name
        varchar(50) type
        text base_url
        boolean active
        timestamp last_checked_at
        timestamp created_at
        timestamp updated_at
    }

    OPPORTUNITIES {
        uuid id PK
        uuid source_id FK
        varchar(255) external_id
        varchar(500) title
        varchar(255) company
        text description
        text url
        varchar(50) opportunity_type
        text location
        boolean remote
        varchar(50) experience_level
        timestamp application_deadline
        timestamp published_at
        numeric(12_2) salary_min
        numeric(12_2) salary_max
        varchar(10) currency
        varchar(30) status
        varchar(64) content_hash
        timestamp created_at
        timestamp updated_at
    }

    OPPORTUNITY_SKILLS {
        uuid id PK
        uuid opportunity_id FK
        varchar(100) skill
        timestamp created_at
    }

    USER_PREFERENCES {
        uuid id PK
        uuid user_id FK
        text_array target_roles
        text_array target_skills
        text_array preferred_locations
        text_array experience_levels
        text_array opportunity_types
        varchar(20) remote_preference
        integer minimum_match_score
        timestamp created_at
        timestamp updated_at
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        uuid opportunity_id FK
        varchar(30) channel
        varchar(30) status
        timestamp sent_at
        timestamp created_at
    }
```

---

## 3. Table Details & Constraints

### 3.1 `users`
* **Primary Key**: `id` (`uuid`)
* **Unique Constraints**: `users_email_key` (`email`)
* **Indexes**: `users_pkey` (`id`), `users_email_key` (`email`)
* **Referenced By**:
  * `user_preferences.user_id` $\rightarrow$ `ON DELETE CASCADE`
  * `notifications.user_id` $\rightarrow$ `ON DELETE CASCADE`

### 3.2 `sources`
* **Primary Key**: `id` (`uuid`)
* **Check Constraints**:
  * `sources_type_check`: `type IN ('job_portal', 'company_career', 'hackathon', 'internship', 'competition', 'other')`
* **Indexes**:
  * `sources_pkey` (`id`)
  * `idx_sources_active` (`active`)
* **Referenced By**:
  * `opportunities.source_id` $\rightarrow$ `ON DELETE CASCADE`

### 3.3 `opportunities`
* **Primary Key**: `id` (`uuid`)
* **Foreign Keys**:
  * `source_id` $\rightarrow$ `sources(id)` `ON DELETE CASCADE`
* **Check Constraints**:
  * `opportunities_status_check`: `status IN ('active', 'expired', 'closed')`
  * `opportunities_type_check`: `opportunity_type IN ('job', 'internship', 'hackathon', 'competition', 'fellowship', 'scholarship', 'other')`
* **Indexes**:
  * `opportunities_pkey` (`id`)
  * `idx_opportunities_source_id` (`source_id`)
  * `idx_opportunities_status` (`status`)
  * `idx_opportunities_type` (`opportunity_type`)
  * `idx_opportunities_deadline` (`application_deadline`)

### 3.4 `opportunity_skills`
* **Primary Key**: `id` (`uuid`)
* **Foreign Keys**:
  * `opportunity_id` $\rightarrow$ `opportunities(id)` `ON DELETE CASCADE`
* **Unique Constraints**:
  * `unique_opportunity_skill`: `(opportunity_id, skill)`
* **Indexes**:
  * `opportunity_skills_pkey` (`id`)
  * `idx_opportunity_skills_skill` (`skill`)
  * `unique_opportunity_skill` (`opportunity_id, skill`)

### 3.5 `user_preferences`
* **Primary Key**: `id` (`uuid`)
* **Foreign Keys**:
  * `user_id` $\rightarrow$ `users(id)` `ON DELETE CASCADE`
* **Indexes**:
  * `user_preferences_pkey` (`id`)
* **Defaults**: `minimum_match_score = 70`

### 3.6 `notifications`
* **Primary Key**: `id` (`uuid`)
* **Foreign Keys**:
  * `user_id` $\rightarrow$ `users(id)` `ON DELETE CASCADE`
  * `opportunity_id` $\rightarrow$ `opportunities(id)` `ON DELETE CASCADE`
* **Check Constraints**:
  * `notifications_channel_check`: `channel IN ('email', 'telegram', 'discord', 'whatsapp', 'push')`
  * `notifications_status_check`: `status IN ('pending', 'sent', 'failed')`
* **Unique Constraints**:
  * `unique_user_opportunity_channel`: `(user_id, opportunity_id, channel)` — **Crucial for idempotent notification dispatch**
* **Indexes**:
  * `notifications_pkey` (`id`)
  * `idx_notifications_user_id` (`user_id`)
  * `unique_user_opportunity_channel` (`user_id, opportunity_id, channel`)

---

## 4. Deduplication Strategy via Existing Schema

Deduplication occurs at the application level before insertion, backed by database query indexing:

1. **Exact Source ID Match**:
   `SELECT id FROM opportunities WHERE source_id = :source_id AND external_id = :external_id LIMIT 1;`
2. **URL Match**:
   `SELECT id FROM opportunities WHERE url = :cleaned_url LIMIT 1;`
3. **Content Hash Match**:
   `SELECT id FROM opportunities WHERE content_hash = :content_hash LIMIT 1;`
4. **Fuzzy Title + Company Match**:
   `SELECT id FROM opportunities WHERE LOWER(title) = :title AND LOWER(company) = :company AND status = 'active' LIMIT 1;`

---

## 5. Future Schema Evolution: `opportunity_matches` Table

### Rationale
In the current MVP schema, matching results and AI evaluations are computed in real time during the pipeline run and used directly for notification dispatch.

For Phase 7 (Frontend Dashboard & Analytics), we will introduce a dedicated `opportunity_matches` table to persist:
* Historical match scores over time
* AI feedback and skill gap analysis
* User feedback (marked as applied, dismissed, or starred)

### Proposed Future Migration (Post-MVP)
```sql
CREATE TABLE opportunity_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    opportunity_id UUID NOT NULL REFERENCES opportunities(id) ON DELETE CASCADE,
    rule_score NUMERIC(5,2) NOT NULL,
    ai_score NUMERIC(5,2),
    final_score NUMERIC(5,2) NOT NULL,
    matched_skills TEXT[] DEFAULT '{}',
    missing_skills TEXT[] DEFAULT '{}',
    recommendation VARCHAR(50),
    reasoning TEXT,
    user_action VARCHAR(30) DEFAULT 'unreviewed' CHECK (user_action IN ('unreviewed', 'saved', 'applied', 'dismissed')),
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_user_opportunity_match UNIQUE (user_id, opportunity_id)
);

CREATE INDEX idx_opportunity_matches_user_score ON opportunity_matches (user_id, final_score DESC);
```

> **Note**: This future table will **NOT** be created during the initial MVP phase. The existing 6 tables are 100% sufficient for the end-to-end ingestion, matching, AI analysis, and notification loop.

