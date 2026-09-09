import uuid
import pytest
from httpx import AsyncClient

EXISTING_SOURCE_ID = "c944bf12-e86b-4f05-b485-785b46f7fd6b"
NON_EXISTENT_ID = "00000000-0000-0000-0000-000000000000"


@pytest.mark.asyncio
async def test_list_sources(client: AsyncClient):
    """Test listing all sources."""
    response = await client.get("/api/sources")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert any(s["id"] == EXISTING_SOURCE_ID for s in data)


@pytest.mark.asyncio
async def test_list_sources_filter_active(client: AsyncClient):
    """Test filtering sources by active flag."""
    response = await client.get("/api/sources?active=true")
    assert response.status_code == 200
    data = response.json()
    assert all(s["active"] is True for s in data)


@pytest.mark.asyncio
async def test_list_sources_invalid_type(client: AsyncClient):
    """Test 400 error on invalid source type query."""
    response = await client.get("/api/sources?type=invalid_type_name")
    assert response.status_code == 400
    assert "invalid source type" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_existing_source(client: AsyncClient):
    """Test retrieving existing source."""
    response = await client.get(f"/api/sources/{EXISTING_SOURCE_ID}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == EXISTING_SOURCE_ID
    assert data["name"] == "Test Job Portal"
    assert data["type"] == "job_portal"


@pytest.mark.asyncio
async def test_get_non_existent_source(client: AsyncClient):
    """Test 404 for unknown source UUID."""
    response = await client.get(f"/api/sources/{NON_EXISTENT_ID}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_update_delete_source_lifecycle(client: AsyncClient):
    """Test full CRUD lifecycle for a temporary source."""
    # 1. Create
    create_payload = {
        "name": "Pytest Temp Source",
        "type": "hackathon",
        "base_url": "https://example.com/hackathons-feed",
        "active": True,
    }
    create_res = await client.post("/api/sources", json=create_payload)
    assert create_res.status_code == 201
    created_source = create_res.json()
    temp_id = created_source["id"]
    assert created_source["name"] == "Pytest Temp Source"
    assert created_source["type"] == "hackathon"

    try:
        # 2. Update
        update_payload = {"name": "Pytest Temp Source Renamed", "active": False}
        patch_res = await client.patch(f"/api/sources/{temp_id}", json=update_payload)
        assert patch_res.status_code == 200
        patched = patch_res.json()
        assert patched["name"] == "Pytest Temp Source Renamed"
        assert patched["active"] is False

        # 3. Read single
        get_res = await client.get(f"/api/sources/{temp_id}")
        assert get_res.status_code == 200
        assert get_res.json()["name"] == "Pytest Temp Source Renamed"
    finally:
        # 4. Delete cleanup
        del_res = await client.delete(f"/api/sources/{temp_id}")
        assert del_res.status_code == 204

        # 5. Confirm deleted
        check_res = await client.get(f"/api/sources/{temp_id}")
        assert check_res.status_code == 404

