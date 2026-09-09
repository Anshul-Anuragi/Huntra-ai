import json
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4
import httpx
import pytest
from httpx import AsyncClient

from app.ai.base import BaseAIProvider
from app.ai.prompt import build_evaluation_prompt
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.mock_provider import MockAIProvider
from app.ai.schemas import RecommendationType, Stage2AIEvaluation, UrgencyType
from app.ai.service import AIService
from app.matching.schemas import OpportunityMatchEvaluation, UserMatchingResponse
from app.schemas.opportunity import OpportunityRead
from app.schemas.preference import UserPreferenceRead
from app.services.matching_service import MatchingService

FIXED_NOW = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
TEST_USER_ID = UUID("704ff98d-3d04-4a05-9f74-fa9b8a82a214")


# ==========================================
# 1. Schema & Validation Tests
# ==========================================

def test_stage2_schema_valid():
    data = {
        "relevance_score": 87,
        "recommendation": "strong_match",
        "confidence": 0.91,
        "matched_requirements": ["Python", "Machine Learning", "PyTorch"],
        "missing_requirements": ["TensorFlow"],
        "key_reasons": ["Strong alignment with target ML role"],
        "concerns": ["TensorFlow not explicitly mentioned"],
        "application_urgency": "medium",
    }
    eval_res = Stage2AIEvaluation.model_validate(data)
    assert eval_res.relevance_score == 87
    assert eval_res.recommendation == RecommendationType.STRONG_MATCH
    assert eval_res.confidence == 0.91
    assert len(eval_res.matched_requirements) == 3
    assert len(eval_res.missing_requirements) == 1
    assert eval_res.application_urgency == UrgencyType.MEDIUM


def test_stage2_schema_normalization():
    # Test normalization of recommendation synonyms and percentage confidence
    data = {
        "relevance_score": "95.4",
        "recommendation": "Consider",  # maps to good_match
        "confidence": 95.0,            # 95% -> 0.95
        "matched_requirements": ["Python"],
        "missing_requirements": [],
        "key_reasons": ["Good fit"],
        "concerns": [],
        "application_urgency": "Urgent", # maps to high
    }
    eval_res = Stage2AIEvaluation.model_validate(data)
    assert eval_res.relevance_score == 95
    assert eval_res.recommendation == RecommendationType.GOOD_MATCH
    assert eval_res.confidence == 0.95
    assert eval_res.application_urgency == UrgencyType.HIGH


def test_stage2_schema_invalid_relevance_score():
    data = {
        "relevance_score": "not_a_number",
        "recommendation": "strong_match",
    }
    with pytest.raises(Exception):
        Stage2AIEvaluation.model_validate(data)


# ==========================================
# 2. Prompt Architecture Tests
# ==========================================

def test_build_evaluation_prompt_sanitization():
    user_data = {
        "target_roles": ["ML Engineer"],
        "target_skills": ["Python", "PyTorch"],
        "preferred_locations": ["Bangalore"],
    }
    opp_data = {
        "title": "Machine Learning Intern",
        "company": "Test Labs",
        "opportunity_type": "internship",
        "location": "Bangalore",
        "remote": True,
        "skills": ["Python", "PyTorch"],
        "description": "Develop deep learning pipelines.",
    }
    prompt = build_evaluation_prompt(user_data, opp_data)
    assert "Machine Learning Intern" in prompt
    assert "Test Labs" in prompt
    assert "Python, PyTorch" in prompt or "'Python', 'PyTorch'" in prompt
    assert "Develop deep learning pipelines." in prompt


# ==========================================
# 3. Provider Tests (Gemini & Mock)
# ==========================================

@pytest.mark.asyncio
async def test_mock_provider_success():
    provider = MockAIProvider(default_score=90)
    opp = {"title": "AI Engineer", "company": "AI Inc", "skills": ["Python"]}
    pref = {"target_roles": ["AI Engineer"], "target_skills": ["Python"]}

    result = await provider.evaluate_match(opp, pref)
    assert isinstance(result, Stage2AIEvaluation)
    assert result.relevance_score == 90
    assert result.recommendation == RecommendationType.STRONG_MATCH


@pytest.mark.asyncio
async def test_gemini_provider_mocked_success():
    mock_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps({
                                "relevance_score": 88,
                                "recommendation": "strong_match",
                                "confidence": 0.93,
                                "matched_requirements": ["Python", "PyTorch"],
                                "missing_requirements": [],
                                "key_reasons": ["Direct match for ML role"],
                                "concerns": [],
                                "application_urgency": "high",
                            })
                        }
                    ]
                }
            }
        ]
    }

    mock_resp = httpx.Response(
        status_code=200,
        json=mock_payload,
        request=httpx.Request("POST", "https://test.com"),
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_resp):
        provider = GeminiProvider(api_key="test-key", model="gemini-1.5-flash")
        res = await provider.evaluate_match({"title": "ML Engineer"}, {"target_roles": ["ML Engineer"]})
        assert res.relevance_score == 88
        assert res.recommendation == RecommendationType.STRONG_MATCH
        assert res.application_urgency == UrgencyType.HIGH


@pytest.mark.asyncio
async def test_gemini_provider_error_handling():
    # 1. Missing API key
    provider_no_key = GeminiProvider(api_key=None)
    with pytest.raises(ValueError, match="GEMINI_API_KEY is not configured"):
        await provider_no_key.evaluate_match({}, {})

    # 2. Rate limit 429
    mock_429 = httpx.Response(
        status_code=429,
        text="Rate limit exceeded",
        request=httpx.Request("POST", "https://test.com"),
    )
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_429):
        provider = GeminiProvider(api_key="test-key")
        with pytest.raises(RuntimeError, match="rate limit"):
            await provider.evaluate_match({"title": "Job"}, {})

    # 3. Malformed JSON
    mock_bad_json = httpx.Response(
        status_code=200,
        json={"candidates": [{"content": {"parts": [{"text": "Not valid JSON {"}]}}]},
        request=httpx.Request("POST", "https://test.com"),
    )
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_bad_json):
        provider = GeminiProvider(api_key="test-key")
        with pytest.raises(ValueError, match="Malformed JSON"):
            await provider.evaluate_match({"title": "Job"}, {})


# ==========================================
# 4. Failure Isolation & Service Tests
# ==========================================

@pytest.mark.asyncio
async def test_ai_service_failure_isolation():
    failing_provider = MockAIProvider(should_fail=True)
    opp = OpportunityRead(
        id=uuid4(),
        source_id=uuid4(),
        title="ML Engineer",
        url="https://example.com/job",
        opportunity_type="job",
        status="active",
    )
    pref = UserPreferenceRead(
        id=uuid4(),
        user_id=uuid4(),
        target_roles=["ML Engineer"],
    )

    # AIService must catch the exception and return None gracefully
    result = await AIService.evaluate_opportunity(opp, pref, provider=failing_provider)
    assert result is None


# ==========================================
# 5. Eligibility Gating & API Integration Tests
# ==========================================

@pytest.mark.asyncio
async def test_matching_endpoint_default_include_ai_false(client: AsyncClient):
    # Default call without query param -> include_ai is False -> stage2_ai_evaluation is None
    response = await client.post(f"/api/matching/users/{TEST_USER_ID}")
    assert response.status_code == 200
    data = response.json()

    assert data["user_id"] == str(TEST_USER_ID)
    assert len(data["qualified_matches"]) >= 1
    for match in data["qualified_matches"]:
        assert match["stage2_ai_evaluation"] is None


@pytest.mark.asyncio
async def test_matching_endpoint_include_ai_true_with_mock_provider(client: AsyncClient):
    mock_provider = MockAIProvider(default_score=92)

    with patch("app.ai.service.AIService.get_provider", return_value=mock_provider):
        response = await client.post(f"/api/matching/users/{TEST_USER_ID}?include_ai=true")
        assert response.status_code == 200
        data = response.json()

        assert data["user_id"] == str(TEST_USER_ID)
        assert len(data["qualified_matches"]) >= 1

        for match in data["qualified_matches"]:
            stage1 = match["stage1_rule_match"]
            stage2 = match["stage2_ai_evaluation"]

            # HARD RULE: If stage_2_eligible is True, AI was executed; if False, AI is None
            if stage1["stage_2_eligible"]:
                assert stage2 is not None
                assert stage2["relevance_score"] == 92
                assert stage2["recommendation"] == "strong_match"
                assert match["qualified_for_notification"] is True
            else:
                assert stage2 is None
                assert match["qualified_for_notification"] is False


@pytest.mark.asyncio
async def test_matching_endpoint_ai_failure_does_not_break_api(client: AsyncClient):
    failing_provider = MockAIProvider(should_fail=True)

    with patch("app.ai.service.AIService.get_provider", return_value=failing_provider):
        response = await client.post(f"/api/matching/users/{TEST_USER_ID}?include_ai=true")
        assert response.status_code == 200
        data = response.json()

        assert data["user_id"] == str(TEST_USER_ID)
        assert len(data["qualified_matches"]) >= 1

        # Stage-1 results must remain completely valid even when AI fails
        top_match = data["qualified_matches"][0]
        assert top_match["stage1_rule_match"]["total_score"] > 0
        assert top_match["stage2_ai_evaluation"] is None
        assert top_match["qualified_for_notification"] is True

