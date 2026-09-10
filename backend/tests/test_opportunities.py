import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy import delete

from tests.conftest import TestAsyncSessionLocal
from app.db.models.opportunity import Opportunity

EXISTING_SOURCE_ID = "c944bf12-e86b-4f05-b485-785b46f7fd6b"
EXISTING_OPP_ID = "816bda60-5616-46e3-966a-88820ea43f09"
NON_EXISTENT_ID = "00000000-0000-0000-0000-000000000000"


@pytest.mark.asyncio
async def test_list_opportunities(client: AsyncClient):
    """Test listing opportunities and pagination structure."""
    response = await client.get(f"/api/opportunities?source_id={EXISTING_SOURCE_ID}")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "items" in data
    assert data["total"] >= 1
    assert any(item["id"] == EXISTING_OPP_ID for item in data["items"])



@pytest.mark.asyncio
async def test_get_existing_opportunity(client: AsyncClient):
    """Test reading the existing live opportunity."""
    response = await client.get(f"/api/opportunities/{EXISTING_OPP_ID}")
    assert response.status_code == 200
    opp = response.json()
    assert opp["id"] == EXISTING_OPP_ID
    assert opp["title"] == "Machine Learning Engineer Intern"
    assert opp["company"] == "Test AI Labs"
    assert opp["opportunity_type"] == "internship"
    assert opp["remote"] is True
    assert opp["salary_min"] == "30000.00"


@pytest.mark.asyncio
async def test_get_non_existent_opportunity(client: AsyncClient):
    """Test 404 for unknown opportunity ID."""
    response = await client.get(f"/api/opportunities/{NON_EXISTENT_ID}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_filter_opportunities(client: AsyncClient):
    """Test filtering by type and remote status."""
    response = await client.get("/api/opportunities?opportunity_type=internship&remote=true")
    assert response.status_code == 200
    data = response.json()
    assert all(o["opportunity_type"] == "internship" for o in data["items"])
    assert all(o["remote"] is True for o in data["items"])


@pytest.mark.asyncio
async def test_ingest_and_deduplicate_opportunity(client: AsyncClient):
    """
    Test full ingestion, deduplication, URL normalization, and skill synchronization.
    """
    unique_tag = uuid.uuid4().hex[:8]
    ext_id = f"TEST-INGEST-{unique_tag}"
    base_url = f"https://example.com/jobs/{ext_id}"
    url_with_tracking = f"{base_url}?utm_source=twitter&utm_medium=social&ref=123"

    payload = {
        "source_id": EXISTING_SOURCE_ID,
        "external_id": ext_id,
        "title": f"Senior AI Systems Engineer {unique_tag}",
        "company": f"Pytest Test Corp {unique_tag}",
        "description": "Building high-performance LLM infrastructure using Python, CUDA, and FastAPI.",
        "url": url_with_tracking,
        "opportunity_type": "job",
        "location": "Bangalore, India",
        "remote": True,
        "experience_level": "senior",
        "skills": ["Python", "FastAPI", "CUDA", "LLM"],
    }

    created_id = None
    try:
        # 1. First Ingestion -> 201 Created
        res1 = await client.post("/api/opportunities", json=payload)
        assert res1.status_code == 201
        data1 = res1.json()
        assert data1["action"] == "created"
        created_opp = data1["opportunity"]
        created_id = created_opp["id"]
        # Verify URL was normalized (tracking params stripped)
        assert created_opp["url"] == base_url
        assert "CUDA" in created_opp["skills"]
        assert "FastAPI" in created_opp["skills"]

        # 2. Duplicate Ingestion with identical payload -> 200 Duplicate
        res2 = await client.post("/api/opportunities", json=payload)
        assert res2.status_code == 200
        data2 = res2.json()
        assert data2["action"] == "duplicate"
        assert data2["opportunity"]["id"] == created_id

        # 3. Update Ingestion (same external_id but new description and added skills) -> 200 Updated
        updated_payload = dict(payload)
        updated_payload["description"] = "Updated description with more details."
        updated_payload["skills"] = ["Python", "FastAPI", "CUDA", "LLM", "Docker", "PyTorch"]

        res3 = await client.post("/api/opportunities", json=updated_payload)
        assert res3.status_code == 200
        data3 = res3.json()
        assert data3["action"] == "updated"
        assert data3["opportunity"]["id"] == created_id
        assert data3["opportunity"]["description"] == "Updated description with more details."
        assert "Docker" in data3["opportunity"]["skills"]
        assert "PyTorch" in data3["opportunity"]["skills"]

    finally:
        # Cleanup created test opportunity to keep database clean
        if created_id:
            async with TestAsyncSessionLocal() as session:
                await session.execute(
                    delete(Opportunity).where(Opportunity.id == uuid.UUID(created_id))
                )
                await session.commit()
