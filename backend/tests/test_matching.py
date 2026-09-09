from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.matching.matcher import calculate_match
from app.matching.role_aliases import evaluate_role_match
from app.matching.schemas import MatchResult
from app.matching.skill_aliases import evaluate_skills_overlap, normalize_skill
from app.schemas.opportunity import OpportunityRead
from app.schemas.preference import UserPreferenceRead

FIXED_NOW = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
TEST_USER_ID = UUID("704ff98d-3d04-4a05-9f74-fa9b8a82a214")
TEST_OPPORTUNITY_ID = UUID("816bda60-5616-46e3-966a-88820ea43f09")



# ==========================================
# 1. Unit Tests: Role Matching
# ==========================================

def test_role_match_exact():
    score, match, reason = evaluate_role_match(["ML Engineer", "Data Scientist"], "ML Engineer")
    assert score == 30.0
    assert match is True
    assert "Exact role match" in reason


def test_role_match_alias_cluster():
    score, match, reason = evaluate_role_match(["Machine Learning Engineer"], "Senior ML Engineer")
    assert score == 30.0
    assert match is True
    assert "30/30" in reason


def test_role_match_related_overlap():
    score, match, reason = evaluate_role_match(["Backend Developer"], "Full Stack Software Engineer (Backend Focus)")
    assert score >= 20.0
    assert match is True


def test_role_match_weak():
    score, match, reason = evaluate_role_match(["AI Engineer"], "Civil Engineer")
    assert score == 10.0
    assert match is False


def test_role_match_none():
    score, match, reason = evaluate_role_match(["Data Scientist"], "Chief Marketing Officer")
    assert score == 0.0
    assert match is False


def test_role_match_empty_preference():
    score, match, reason = evaluate_role_match(None, "Software Engineer")
    assert score == 30.0
    assert match is True


# ==========================================
# 2. Unit Tests: Skill Matching
# ==========================================

def test_skill_normalization():
    assert normalize_skill("Postgres") == "postgresql"
    assert normalize_skill("ML") == "machine learning"
    assert normalize_skill("TS") == "typescript"
    assert normalize_skill("JS") == "javascript"
    assert normalize_skill("PyTorch") == "pytorch"
    assert normalize_skill("K8s") == "kubernetes"


def test_skills_overlap_full():
    target = ["Python", "PostgreSQL", "Docker", "FastAPI"]
    opp_skills = ["python", "postgresql", "docker", "fastapi"]
    score, matched, missing, reason = evaluate_skills_overlap(target, opp_skills)
    assert score == 30.0
    assert len(matched) == 4
    assert len(missing) == 0


def test_skills_overlap_partial_and_aliases():
    target = ["Postgres", "ML", "Docker", "Kubernetes"]
    opp_skills = ["postgresql", "docker"]
    score, matched, missing, reason = evaluate_skills_overlap(target, opp_skills)
    assert score == 15.0  # 2 / 4 * 30
    assert "Postgres" in matched
    assert "Docker" in matched
    assert "ML" in missing
    assert "Kubernetes" in missing


def test_skills_extracted_from_text():
    target = ["Python", "FastAPI", "PostgreSQL"]
    opp_skills = []
    desc = "We are seeking a developer proficient with Python and FastAPI backend services using PostgreSQL."
    score, matched, missing, reason = evaluate_skills_overlap(target, opp_skills, title="Senior Backend", description=desc)
    assert score == 30.0
    assert len(matched) == 3
    assert len(missing) == 0


def test_skills_empty_preference():
    score, matched, missing, reason = evaluate_skills_overlap(None, ["python"])
    assert score == 30.0
    assert matched == []
    assert missing == []


# ==========================================
# 3. Unit Tests: Location, Exp, Type, Recency
# ==========================================

from app.matching.matcher import (
    evaluate_location_match,
    evaluate_experience_match,
    evaluate_type_match,
    evaluate_recency_score,
)


def test_location_match_remote_required():
    # Opp is remote -> success
    score, match, reason = evaluate_location_match(["Bangalore"], "required", "Bangalore", True)
    assert score == 15.0
    assert match is True

    # Opp is onsite -> fail
    score, match, reason = evaluate_location_match(["Bangalore"], "required", "Bangalore", False)
    assert score == 0.0
    assert match is False


def test_location_match_city():
    # User flexible, job in preferred city
    score, match, reason = evaluate_location_match(["Bangalore"], "any", "Bangalore, India", False)
    assert score == 15.0
    assert match is True

    # User flexible, job in different city
    score, match, reason = evaluate_location_match(["Bangalore"], "any", "Berlin, Germany", False)
    assert score == 0.0
    assert match is False

    # Job location unknown -> neutral 7.5
    score, match, reason = evaluate_location_match(["Bangalore"], "any", None, False)
    assert score == 7.5
    assert match is True


def test_experience_match_levels():
    # Exact match
    score, match, reason = evaluate_experience_match(["intern"], "intern", "ML Intern")
    assert score == 10.0
    assert match is True

    # Synonym match (entry vs junior)
    score, match, reason = evaluate_experience_match(["entry"], "junior", "Software Engineer")
    assert score == 10.0
    assert match is True

    # Inferred from title when opp exp is None
    score, match, reason = evaluate_experience_match(["intern"], None, "Software Engineering Intern")
    assert score == 10.0
    assert match is True

    # Mismatch
    score, match, reason = evaluate_experience_match(["senior"], "entry", "Junior Developer")
    assert score == 0.0
    assert match is False

    # Unspecified -> neutral 5.0
    score, match, reason = evaluate_experience_match(["senior"], None, "Engineer")
    assert score == 5.0
    assert match is True


def test_type_match_levels():
    score, match, reason = evaluate_type_match(["internship", "hackathon"], "internship")
    assert score == 10.0
    assert match is True

    score, match, reason = evaluate_type_match(["job"], "hackathon")
    assert score == 0.0
    assert match is False

    score, match, reason = evaluate_type_match(None, "job")
    assert score == 10.0
    assert match is True


def test_recency_score_levels():
    # 1 day old -> 5 pts
    score, reason = evaluate_recency_score(FIXED_NOW - timedelta(days=1), now=FIXED_NOW)
    assert score == 5.0

    # 5 days old -> 4 pts
    score, reason = evaluate_recency_score(FIXED_NOW - timedelta(days=5), now=FIXED_NOW)
    assert score == 4.0

    # 10 days old -> 2 pts
    score, reason = evaluate_recency_score(FIXED_NOW - timedelta(days=10), now=FIXED_NOW)
    assert score == 2.0

    # 20 days old -> 0 pts
    score, reason = evaluate_recency_score(FIXED_NOW - timedelta(days=20), now=FIXED_NOW)
    assert score == 0.0

    # None date -> 0 pts
    score, reason = evaluate_recency_score(None, now=FIXED_NOW)
    assert score == 0.0


# ==========================================
# 4. Unit Tests: Pure Matcher (100-pt Formula)
# ==========================================


def test_calculate_match_perfect_score():
    opp = OpportunityRead(
        id=uuid4(),
        source_id=uuid4(),
        title="Machine Learning Engineer Intern",
        company="AI Labs",
        description="Join our team building LLM models using Python, PyTorch, and Docker.",
        url="https://example.com/job/1",
        opportunity_type="internship",
        location="Bangalore, India",
        remote=True,
        experience_level="intern",
        published_at=FIXED_NOW - timedelta(hours=12),
        skills=["Python", "PyTorch", "Docker"],
        status="active",
    )

    pref = UserPreferenceRead(
        id=uuid4(),
        user_id=uuid4(),
        target_roles=["ML Engineer"],
        target_skills=["Python", "PyTorch", "Docker"],
        preferred_locations=["Bangalore"],
        experience_levels=["intern"],
        opportunity_types=["internship"],
        remote_preference="any",
        minimum_match_score=70,
    )

    result = calculate_match(opp, pref, now=FIXED_NOW)

    assert isinstance(result, MatchResult)
    assert result.score_breakdown.role_score == 30.0
    assert result.score_breakdown.skills_score == 30.0
    assert result.score_breakdown.location_score == 15.0
    assert result.score_breakdown.experience_score == 10.0
    assert result.score_breakdown.type_score == 10.0
    assert result.score_breakdown.recency_score == 5.0
    assert result.total_score == 100.0
    assert result.stage_2_eligible is True
    assert result.role_match is True
    assert result.location_match is True
    assert result.experience_match is True
    assert result.type_match is True


def test_calculate_match_low_score_below_threshold():
    opp = OpportunityRead(
        id=uuid4(),
        source_id=uuid4(),
        title="Marketing Specialist",
        company="Retail Corp",
        description="Lead offline marketing campaigns.",
        url="https://example.com/job/2",
        opportunity_type="job",
        location="Berlin, Germany",
        remote=False,
        experience_level="senior",
        published_at=FIXED_NOW - timedelta(days=20),
        skills=["Marketing", "Sales"],
        status="active",
    )

    pref = UserPreferenceRead(
        id=uuid4(),
        user_id=uuid4(),
        target_roles=["Software Engineer"],
        target_skills=["Python", "Go"],
        preferred_locations=["Bangalore"],
        experience_levels=["intern", "entry"],
        opportunity_types=["internship"],
        remote_preference="required",
        minimum_match_score=70,
    )

    result = calculate_match(opp, pref, now=FIXED_NOW)

    assert result.total_score < 30.0
    assert result.stage_2_eligible is False
    assert result.role_match is False
    assert result.location_match is False


def test_calculate_match_neutral_defaults():
    # When user specifies empty preferences, neutral full scores apply
    opp = OpportunityRead(
        id=uuid4(),
        source_id=uuid4(),
        title="General Engineer",
        url="https://example.com/job/3",
        opportunity_type="job",
        location=None,
        remote=False,
        experience_level=None,
        published_at=None,
        skills=[],
        status="active",
    )

    pref = UserPreferenceRead(
        id=uuid4(),
        user_id=uuid4(),
        target_roles=None,
        target_skills=None,
        preferred_locations=None,
        experience_levels=None,
        opportunity_types=None,
        remote_preference=None,
        minimum_match_score=70,
    )

    result = calculate_match(opp, pref, now=FIXED_NOW)

    assert result.score_breakdown.role_score == 30.0
    assert result.score_breakdown.skills_score == 30.0
    assert result.score_breakdown.location_score == 15.0
    assert result.score_breakdown.experience_score == 10.0
    assert result.score_breakdown.type_score == 10.0
    assert result.score_breakdown.recency_score == 0.0  # None date
    assert result.total_score == 95.0
    assert result.stage_2_eligible is True


def test_calculate_match_determinism():
    opp = OpportunityRead(
        id=uuid4(),
        source_id=uuid4(),
        title="Data Engineer",
        url="https://example.com/job/4",
        opportunity_type="job",
        location="San Francisco",
        remote=True,
        experience_level="mid",
        published_at=FIXED_NOW - timedelta(days=4),
        skills=["Python", "SQL", "Spark"],
        status="active",
    )

    pref = UserPreferenceRead(
        id=uuid4(),
        user_id=uuid4(),
        target_roles=["Data Engineer", "Backend Engineer"],
        target_skills=["Python", "SQL", "Postgres"],
        preferred_locations=["San Francisco", "Remote"],
        experience_levels=["mid", "senior"],
        opportunity_types=["job"],
        remote_preference="prefer_remote",
        minimum_match_score=70,
    )

    first_result = calculate_match(opp, pref, now=FIXED_NOW)
    for _ in range(50):
        next_result = calculate_match(opp, pref, now=FIXED_NOW)
        assert first_result.total_score == next_result.total_score
        assert first_result.score_breakdown == next_result.score_breakdown
        assert first_result.matched_skills == next_result.matched_skills
        assert first_result.stage_2_eligible == next_result.stage_2_eligible


# ==========================================
# 4. Integration Tests: POST /api/matching/users/{user_id}
# ==========================================

@pytest.mark.asyncio
async def test_matching_endpoint_for_existing_user(client: AsyncClient):
    response = await client.post(f"/api/matching/users/{TEST_USER_ID}")
    assert response.status_code == 200
    data = response.json()

    assert data["user_id"] == str(TEST_USER_ID)
    assert "evaluated_count" in data
    assert data["evaluated_count"] >= 1
    assert "qualified_matches" in data
    assert isinstance(data["qualified_matches"], list)

    if data["qualified_matches"]:
        match = data["qualified_matches"][0]
        assert "opportunity_id" in match
        assert "title" in match
        assert "stage1_rule_match" in match
        stage1 = match["stage1_rule_match"]
        assert "total_score" in stage1
        assert "score_breakdown" in stage1
        assert "matched_skills" in stage1
        assert "stage_2_eligible" in stage1


@pytest.mark.asyncio
async def test_matching_endpoint_specific_opportunity(client: AsyncClient):
    response = await client.post(
        f"/api/matching/users/{TEST_USER_ID}?opportunity_id={TEST_OPPORTUNITY_ID}"
    )
    assert response.status_code == 200
    data = response.json()

    assert data["user_id"] == str(TEST_USER_ID)
    assert data["evaluated_count"] == 1
    assert len(data["qualified_matches"]) == 1
    assert data["qualified_matches"][0]["opportunity_id"] == str(TEST_OPPORTUNITY_ID)


@pytest.mark.asyncio
async def test_matching_endpoint_user_not_found(client: AsyncClient):
    non_existent = uuid4()
    response = await client.post(f"/api/matching/users/{non_existent}")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_matching_endpoint_opportunity_not_found(client: AsyncClient):
    non_existent = uuid4()
    response = await client.post(
        f"/api/matching/users/{TEST_USER_ID}?opportunity_id={non_existent}"
    )
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
