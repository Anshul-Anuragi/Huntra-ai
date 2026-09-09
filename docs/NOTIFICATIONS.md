# Opportunity Radar — Notification Service Architecture

## 1. Multi-Channel Abstraction

```mermaid
flowchart TD
    Q[Qualified Match] --> NS[Notification Service]
    NS --> CR{Channel Router}
    CR -- Telegram --> TG[Telegram Channel Adapter]
    CR -- Email --> EM[Email Adapter]
    CR -- Discord --> DC[Discord Webhook Adapter]
    TG --> DB[(Update notifications Table)]
```

---

## 2. Idempotency & Delivery Tracking

PostgreSQL enforces uniqueness on `notifications(user_id, opportunity_id, channel)`.

### Delivery Cycle:
1. **Pre-check**: Verify no record exists with `status IN ('pending', 'sent')`.
2. **Insert**: Create row with `status = 'pending'`.
3. **Dispatch**: Send formatted payload to Telegram API.
4. **Success**: Update `status = 'sent'`, `sent_at = CURRENT_TIMESTAMP`.
5. **Failure**: Update `status = 'failed'`, enabling retry during subsequent runs.

