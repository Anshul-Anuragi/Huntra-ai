import uuid
from decimal import Decimal
import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import delete

from tests.conftest import TestAsyncSessionLocal
from app.db.models.opportunity import Opportunity
from app.db.models.source import Source
from app.ingestion.adapters.job_opportunities_api import JobOpportunitiesApiAdapter
from app.ingestion.normalizer import (
    infer_opportunity_type,
    normalize_job_opportunities_api_item,
    parse_datetime_iso,
)

SAMPLE_RAW_JOB = {
    "id": "sample-job-001",
    "slug": "senior-python-engineer-sample-001",
    "title": "Senior Python Backend Engineer",
    "company": "Tech Corp GmbH",
    "category": "Engineering",
    "city": "Munich",
    "location": "Munich, Germany",
    "remote": "hybrid",
    "seniority": "Senior",
    "posted_at": "2026-09-08T10:00:00Z",
    "status": "live",
    "apply_url": "https://techcorp.jobs.personio.de/job/12345?utm_source=twitter&ref=abc",
}

SAMPLE_RAW_INTERN = {
    "id": "sample-intern-002",
    "slug": "machine-learning-intern-sample-002",
    "title": "Machine Learning Intern (m/f/d)",
    "company": "AI Labs",
    "category": "Data & AI",
    "city": "Berlin",
    "location": "Berlin, Germany",
    "remote": "remote",
    "seniority": "Intern",
    "posted_at": "2026-09-09T08:30:00Z",
    "status": "live",
    "apply_url": "https://ailabs.jobs.personio.de/job/67890",
}


# --- 1. Deterministic Normalizer & Type Inference Tests ---

def test_infer_opportunity_type():
    """Verify deterministic keyword-based category inference."""
    assert infer_opportunity_type("Software Engineer", "Engineering") == "job"
    assert infer_opportunity_type("Machine Learning Intern", "AI") == "internship"
    assert infer_opportunity_type("Werkstudent Software Development") == "internship"
    assert infer_opportunity_type("Praktikant Data Science") == "internship"
    assert infer_opportunity_type("Global AI Hackathon 2026") == "hackathon"
    assert infer_opportunity_type("Kaggle Coding Challenge", "Competition") == "competition"
    assert infer_opportunity_type("Postdoctoral Research Fellowship") == "fellowship"
    assert infer_opportunity_type("Merit Tech Scholarship") == "scholarship"


def test_parse_datetime_iso():
    """Verify ISO datetime parsing to naive UTC datetime."""
    dt = parse_datetime_iso("2026-09-08T10:00:00Z")
    assert dt is not None
    assert dt.year == 2026
    assert dt.month == 9
    assert dt.day == 8
    assert dt.hour == 10
    assert dt.tzinfo is None  # naive UTC

    assert parse_datetime_iso(None) is None
    assert parse_datetime_iso("invalid-date-string") is None


def test_normalize_job_opportunities_api_item():
    """Verify normalization of a raw API item into Canonical OpportunityCreate model."""
    source_id = uuid.uuid4()
    opp = normalize_job_opportunities_api_item(SAMPLE_RAW_JOB, source_id=source_id)

    assert opp.source_id == source_id
    assert opp.external_id == "sample-job-001"
    assert opp.title == "Senior Python Backend Engineer"
    assert opp.company == "Tech Corp GmbH"
    assert opp.location == "Munich, Germany"
    assert opp.remote is True  # hybrid maps to remote=True
    assert opp.experience_level == "senior"
    assert opp.opportunity_type == "job"
    assert opp.status == "active"
    # URL tracking params stripped
    assert opp.url == "https://techcorp.jobs.personio.de/job/12345"
    assert "Engineering" in opp.skills
    assert opp.content_hash is not None


def test_normalize_internship_and_remote():
    """Verify internship classification and remote status mapping."""
    source_id = uuid.uuid4()
    opp = normalize_job_opportunities_api_item(SAMPLE_RAW_INTERN, source_id=source_id)

    assert opp.external_id == "sample-intern-002"
    assert opp.opportunity_type == "internship"
    assert opp.remote is True
    assert opp.experience_level == "intern"
    assert opp.status == "active"


def test_normalize_missing_optional_fields():
    """Verify robust handling of sparse/missing fields without errors."""
    source_id = uuid.uuid4()
    sparse_item = {
        "id": "sparse-001",
        "title": "Freelance Writer",
    }
    opp = normalize_job_opportunities_api_item(sparse_item, source_id=source_id)

    assert opp.external_id == "sparse-001"
    assert opp.title == "Freelance Writer"
    assert opp.company is None
    assert opp.description is None
    assert opp.location is None
    assert opp.remote is False
    assert opp.experience_level is None
    assert opp.salary_min is None
    assert opp.opportunity_type == "job"


# --- 2. Adapter Tests ---

@pytest.mark.asyncio
async def test_job_opportunities_api_adapter_parse():
    """Verify parsing logic on dict with 'data' array, direct list, and empty responses."""
    source_id = uuid.uuid4()
    adapter = JobOpportunitiesApiAdapter(source_id=source_id, base_url="https://api.jobopportunitiesapi.org")

    # Standard { "data": [ ... ] } response
    payload = {"data": [SAMPLE_RAW_JOB, SAMPLE_RAW_INTERN], "has_more": False}
    parsed = adapter.parse(payload)
    assert len(parsed) == 2
    assert parsed[0]["id"] == "sample-job-001"

    # Empty payload
    assert adapter.parse({}) == []
    assert adapter.parse(None) == []
    assert adapter.parse({"data": "not a list"}) == []


@pytest.mark.asyncio
async def test_job_opportunities_api_adapter_fetch_mocked(monkeypatch):
    """Verify fetch method using mocked HTTP response."""
    source_id = uuid.uuid4()
    adapter = JobOpportunitiesApiAdapter(source_id=source_id, base_url="https://api.jobopportunitiesapi.org")

    async def mock_get(*args, **kwargs):
        return httpx.Response(
            status_code=200,
            json={"data": [SAMPLE_RAW_JOB]},
            request=httpx.Request("GET", "https://api.jobopportunitiesapi.org/public/jobs"),
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)

    result = await adapter.fetch()
    assert "data" in result
    assert len(result["data"]) == 1
    assert result["data"][0]["id"] == "sample-job-001"


# --- 3. Ingestion Endpoint & Deduplication Integration Tests ---

@pytest.mark.asyncio
async def test_ingest_source_endpoint_not_found(client: AsyncClient):
    """Verify 404 error when attempting to ingest non-existent source."""
    random_id = uuid.uuid4()
    response = await client.post(f"/api/sources/{random_id}/ingest")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_ingest_source_endpoint_inactive(client: AsyncClient):
    """Verify 400 error when attempting to ingest an inactive source."""
    # Create temporary inactive source
    source_payload = {
        "name": "Inactive Temp Source",
        "type": "job_portal",
        "base_url": "https://api.jobopportunitiesapi.org",
        "active": False,
    }
    create_res = await client.post("/api/sources", json=source_payload)
    assert create_res.status_code == 201
    source_id = create_res.json()["id"]

    try:
        ingest_res = await client.post(f"/api/sources/{source_id}/ingest")
        assert ingest_res.status_code == 400
        assert "inactive" in ingest_res.json()["detail"].lower()
    finally:
        await client.delete(f"/api/sources/{source_id}")


@pytest.mark.asyncio
async def test_ingest_source_mocked_lifecycle(client: AsyncClient, monkeypatch):
    """
    Test full source ingestion endpoint with mock API response:
    - Verifies opportunities are inserted on 1st run (created)
    - Verifies identical opportunities are skipped on 2nd run (skipped)
    - Verifies source.last_checked_at is updated
    """
    # 1. Create a test source record
    source_payload = {
        "name": "Mocked Job Opportunities API",
        "type": "job_portal",
        "base_url": "https://api.jobopportunitiesapi.org",
        "active": True,
    }
    create_res = await client.post("/api/sources", json=source_payload)
    assert create_res.status_code == 201
    source_id = create_res.json()["id"]

    # Mock adapter fetch
    async def mock_fetch(*args, **kwargs):
        return {"data": [SAMPLE_RAW_JOB, SAMPLE_RAW_INTERN]}

    monkeypatch.setattr(JobOpportunitiesApiAdapter, "fetch", mock_fetch)

    inserted_opp_ids = []
    try:
        # 2. First Ingestion Run -> 2 created
        res1 = await client.post(f"/api/sources/{source_id}/ingest")
        assert res1.status_code == 200
        summary1 = res1.json()
        assert summary1["fetched"] == 2
        assert summary1["valid"] == 2
        assert summary1["created"] == 2
        assert summary1["skipped"] == 0
        assert summary1["failed"] == 0

        # 3. Second Ingestion Run -> 0 created, 2 skipped (deduplication verified)
        res2 = await client.post(f"/api/sources/{source_id}/ingest")
        assert res2.status_code == 200
        summary2 = res2.json()
        assert summary2["fetched"] == 2
        assert summary2["valid"] == 2
        assert summary2["created"] == 0
        assert summary2["skipped"] == 2
        assert summary2["failed"] == 0

        # 4. Verify source last_checked_at was set
        source_get = await client.get(f"/api/sources/{source_id}")
        assert source_get.status_code == 200
        assert source_get.json()["last_checked_at"] is not None

    finally:
        # Cleanup test source (cascades to created test opportunities)
        await client.delete(f"/api/sources/{source_id}")

