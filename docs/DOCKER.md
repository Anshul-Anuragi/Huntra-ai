# Opportunity Radar — Docker Infrastructure

## 1. Container Topology

```text
Docker Compose Network (opportunity-radar_default)
├── opportunity-radar-postgres (Port 5432 container / 5433 host)
├── opportunity-radar-n8n      (Port 5678 container / 5678 host)
├── opportunity-radar-backend  (Port 8000 container / 8000 host - Optional)
└── opportunity-radar-frontend (Port 3000 container / 3000 host - Next.js)
```

---

## 2. Port Mapping Strategy

* **PostgreSQL**:
  * Internal container communication: `postgres:5432`
  * Host development machine: `localhost:5433`
* **n8n**:
  * Host access: `http://localhost:5678`
* **FastAPI Backend**:
  * Host access: `http://localhost:8000`
* **Next.js Frontend**:
  * Host access: `http://localhost:3000`

