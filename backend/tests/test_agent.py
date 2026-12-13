from uuid import UUID, uuid4
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.agent import OpportunityAgent
from app.agent.prompts import build_agent_synthesis_prompt
from app.agent.schemas import AgentQueryRequest
from app.agent.service import AgentService
from app.agent.tools.evaluation import evaluate_opportunity_semantic_fit
from app.agent.tools.matching import get_opportunity_matches
from app.agent.tools.opportunities import search_opportunities
from app.agent.tools.preferences import get_candidate_preferences
from app.ai.providers.mock_provider import MockAIProvider
from app.db.models.opportunity import Opportunity

EXISTING_USER_ID = UUID("704ff98d-3d04-4a05-9f74-fa9b8a82a214")
EXISTING_OPPORTUNITY_ID = UUID("816bda60-5616-46e3-966a-88820ea43f09")


# =========================================================
# 1. Agent Tool Unit Tests
# =========================================================

@pytest.mark.asyncio
async def test_tool_get_candidate_preferences(db_session: AsyncSession):
    candidate = await get_candidate_preferences(db_session, EXISTING_USER_ID)
    assert candidate is not None
    assert candidate.user_id == EXISTING_USER_ID
    assert candidate.name == "Ans"
    assert "Python" in candidate.target_skills or "Machine Learning" in candidate.target_skills
    assert candidate.remote_preference in ("any", "remote_only", "hybrid", "onsite")


@pytest.mark.asyncio
async def test_tool_get_candidate_preferences_not_found(db_session: AsyncSession):
    candidate = await get_candidate_preferences(db_session, uuid4())
    assert candidate is None


@pytest.mark.asyncio
async def test_tool_search_opportunities(db_session: AsyncSession):
    results = await search_opportunities(db_session, limit=5)
    assert isinstance(results, list)
    assert len(results) >= 1
    assert results[0].id is not None
    assert results[0].title != ""


@pytest.mark.asyncio
async def test_tool_get_opportunity_matches(db_session: AsyncSession):
    matches = await get_opportunity_matches(
        db=db_session,
        user_id=EXISTING_USER_ID,
        opportunity_id=EXISTING_OPPORTUNITY_ID,
    )
    assert len(matches) == 1
    m = matches[0]
    assert m.opportunity_id == EXISTING_OPPORTUNITY_ID
    assert m.total_score >= 80.0
    assert m.stage_2_eligible is True
    assert len(m.matched_skills) > 0


@pytest.mark.asyncio
async def test_tool_evaluate_opportunity_semantic_fit(db_session: AsyncSession):
    candidate = await get_candidate_preferences(db_session, EXISTING_USER_ID)
    assert candidate is not None

    opp = await db_session.get(Opportunity, EXISTING_OPPORTUNITY_ID)
    assert opp is not None

    mock_provider = MockAIProvider(default_score=94)
    eval_res = await evaluate_opportunity_semantic_fit(
        opportunity=opp,
        preferences=candidate.model_dump(),
        ai_provider=mock_provider,
    )
    assert eval_res is not None
    assert eval_res.relevance_score == 94
    assert eval_res.recommendation.value == "strong_match"


# =========================================================
# 2. Agent Engine & Orchestration Tests
# =========================================================

@pytest.mark.asyncio
async def test_agent_run_mock_synthesis(db_session: AsyncSession):
    mock_ai = MockAIProvider(default_score=91)
    agent = OpportunityAgent(ai_provider=mock_ai)

    req = AgentQueryRequest(
        user_id=EXISTING_USER_ID,
        query="Advise me on high-priority ML opportunities and required preparation",
        limit=3,
        include_stage2_ai=True,
    )

    response = await agent.run(db=db_session, request=req)
    assert response.user_id == EXISTING_USER_ID
    assert response.user_name == "Ans"
    assert response.total_evaluated >= 1
    assert len(response.recommendations) >= 1

    top_rec = response.recommendations[0]
    assert top_rec.opportunity_id == EXISTING_OPPORTUNITY_ID
    assert top_rec.stage1_score >= 80.0
    assert top_rec.stage2_relevance == 91
    assert len(top_rec.key_strengths) > 0
    assert len(top_rec.actionable_next_steps) > 0
    assert len(response.skills_gap_analysis) > 0
    assert response.strategic_advice != ""


@pytest.mark.asyncio
async def test_agent_run_specific_opportunity(db_session: AsyncSession):
    mock_ai = MockAIProvider(default_score=88)
    req = AgentQueryRequest(
        user_id=EXISTING_USER_ID,
        opportunity_id=EXISTING_OPPORTUNITY_ID,
        limit=1,
        include_stage2_ai=True,
    )
    response = await AgentService.recommend(db=db_session, request=req, ai_provider=mock_ai)
    assert response.user_id == EXISTING_USER_ID
    assert len(response.recommendations) == 1
    assert response.recommendations[0].opportunity_id == EXISTING_OPPORTUNITY_ID


@pytest.mark.asyncio
async def test_agent_run_user_not_found(db_session: AsyncSession):
    from fastapi import HTTPException
    req = AgentQueryRequest(user_id=uuid4())
    agent = OpportunityAgent()
    with pytest.raises(HTTPException) as exc_info:
        await agent.run(db=db_session, request=req)
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_agent_resilience_on_ai_failure(db_session: AsyncSession):
    # If the AI provider fails completely, agent falls back gracefully to deterministic scores
    failing_mock = MockAIProvider(should_fail=True)
    agent = OpportunityAgent(ai_provider=failing_mock)

    req = AgentQueryRequest(
        user_id=EXISTING_USER_ID,
        limit=2,
        include_stage2_ai=True,
    )
    response = await agent.run(db=db_session, request=req)
    assert response.total_evaluated >= 1
    assert len(response.recommendations) >= 1
    # Fallback still populated recommendation item with Stage-1 score
    assert response.recommendations[0].stage1_score >= 80.0


def test_build_agent_synthesis_prompt():
    prompt = build_agent_synthesis_prompt(
        candidate_profile={"name": "Test User", "target_roles": ["AI Engineer"]},
        evaluations=[{"opportunity_id": str(uuid4()), "title": "AI Intern"}],
        user_query="How do I stand out?",
    )
    assert "Test User" in prompt
    assert "How do I stand out?" in prompt
    assert "AI Intern" in prompt
    assert "REQUIRED JSON SCHEMA" in prompt


# =========================================================
# 3. API Integration Tests
# =========================================================

@pytest.mark.asyncio
async def test_api_post_recommendations(client: AsyncClient):
    payload = {
        "user_id": str(EXISTING_USER_ID),
        "query": "Recommend opportunities for a Machine Learning career",
        "limit": 3,
        "include_stage2_ai": True,
    }
    response = await client.post("/api/agent/recommendations", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == str(EXISTING_USER_ID)
    assert data["user_name"] == "Ans"
    assert "recommendations" in data
    assert len(data["recommendations"]) >= 1
    assert data["recommendations"][0]["opportunity_id"] == str(EXISTING_OPPORTUNITY_ID)
    assert "executive_summary" in data
    assert "strategic_advice" in data


@pytest.mark.asyncio
async def test_api_get_user_recommendations(client: AsyncClient):
    response = await client.get(
        f"/api/agent/users/{EXISTING_USER_ID}/recommendations",
        params={"limit": 2, "query": "Internships only"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == str(EXISTING_USER_ID)
    assert len(data["recommendations"]) >= 1


@pytest.mark.asyncio
async def test_api_recommendations_user_not_found(client: AsyncClient):
    random_id = str(uuid4())
    response = await client.post(
        "/api/agent/recommendations",
        json={"user_id": random_id},
    )
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_api_recommendations_invalid_payload(client: AsyncClient):
    response = await client.post(
        "/api/agent/recommendations",
        json={"user_id": "not-a-valid-uuid"},
    )
    assert response.status_code == 400

