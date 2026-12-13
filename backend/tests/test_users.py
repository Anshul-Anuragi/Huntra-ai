import uuid
import pytest
from httpx import AsyncClient

EXISTING_USER_ID = "704ff98d-3d04-4a05-9f74-fa9b8a82a214"
NON_EXISTENT_ID = "00000000-0000-0000-0000-000000000000"


@pytest.mark.asyncio
async def test_get_existing_user(client: AsyncClient):
    """Verify reading the existing live user."""
    response = await client.get(f"/api/users/{EXISTING_USER_ID}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == EXISTING_USER_ID
    assert data["name"] == "Ans"
    assert data["email"] == "ans@test.com"


@pytest.mark.asyncio
async def test_get_non_existent_user(client: AsyncClient):
    """Verify 404 for unknown user ID."""
    response = await client.get(f"/api/users/{NON_EXISTENT_ID}")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_existing_user_preferences(client: AsyncClient):
    """Verify reading the existing preferences for the live user."""
    response = await client.get(f"/api/users/{EXISTING_USER_ID}/preferences")
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == EXISTING_USER_ID
    assert "Machine Learning Engineer" in data["target_roles"]
    assert "Python" in data["target_skills"]
    assert data["minimum_match_score"] == 70


@pytest.mark.asyncio
async def test_get_preferences_non_existent_user(client: AsyncClient):
    """Verify 404 when querying preferences for unknown user."""
    response = await client.get(f"/api/users/{NON_EXISTENT_ID}/preferences")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_user_preferences(client: AsyncClient):
    """Verify updating preferences and restoring original values."""
    # Read original
    orig_res = await client.get(f"/api/users/{EXISTING_USER_ID}/preferences")
    assert orig_res.status_code == 200
    orig_data = orig_res.json()

    # Update
    payload = {
        "target_roles": ["AI Engineer", "Software Engineer"],
        "target_skills": ["Python", "FastAPI", "PyTorch"],
        "preferred_locations": ["Bangalore", "Remote"],
        "experience_levels": ["intern", "entry"],
        "opportunity_types": ["job", "internship"],
        "remote_preference": "any",
        "minimum_match_score": 75,
    }
    update_res = await client.put(f"/api/users/{EXISTING_USER_ID}/preferences", json=payload)
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["minimum_match_score"] == 75
    assert updated["target_skills"] == ["Python", "FastAPI", "PyTorch"]

    # Restore original to preserve existing state
    restore_payload = {
        "target_roles": orig_data["target_roles"],
        "target_skills": orig_data["target_skills"],
        "preferred_locations": orig_data["preferred_locations"],
        "experience_levels": orig_data["experience_levels"],
        "opportunity_types": orig_data["opportunity_types"],
        "remote_preference": orig_data["remote_preference"],
        "minimum_match_score": orig_data["minimum_match_score"],
    }
    restore_res = await client.put(f"/api/users/{EXISTING_USER_ID}/preferences", json=restore_payload)
    assert restore_res.status_code == 200
    restored = restore_res.json()
    assert restored["minimum_match_score"] == orig_data["minimum_match_score"]


@pytest.mark.asyncio
async def test_create_user_and_preferences(client: AsyncClient):
    """Verify creating a new user and ensuring default preferences are initialized."""
    test_email = f"scout_{uuid.uuid4().hex[:6]}@test.com"
    payload = {
        "name": "Sarah Connor",
        "email": test_email,
    }
    create_res = await client.post("/api/users", json=payload)
    assert create_res.status_code == 201
    user_data = create_res.json()
    assert user_data["name"] == "Sarah Connor"
    assert user_data["email"] == test_email
    new_user_id = user_data["id"]

    # Verify default preferences were automatically seeded
    pref_res = await client.get(f"/api/users/{new_user_id}/preferences")
    assert pref_res.status_code == 200
    pref_data = pref_res.json()
    assert pref_data["user_id"] == new_user_id
    assert "Software Engineer" in pref_data["target_roles"]
    assert pref_data["minimum_match_score"] == 70.0


