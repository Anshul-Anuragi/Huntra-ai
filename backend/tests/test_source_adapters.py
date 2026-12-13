import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, patch
import httpx
import pytest
from httpx import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.source import Source
from app.ingestion.adapters.greenhouse import GreenhouseAdapter, extract_greenhouse_board_token
from app.ingestion.adapters.lever import LeverAdapter, extract_lever_company_id
from app.ingestion.adapters.registry import ADAPTER_REGISTRY, resolve_adapter
from app.ingestion.adapters.remoteok import RemoteOKAdapter
from app.ingestion.adapters.remotive import RemotiveAdapter
from app.services.ingestion_service import IngestionService
from app.services.source_service import SourceService


# =========================================================
# Sample Mock Payloads
# =========================================================

SAMPLE_REMOTEOK_RESPONSE = [
    {
        "legal": "RemoteOK terms of use...",
        "notice": "Do not scrape without user-agent",
    },
    {
        "id": "1137394",
        "slug": "remote-sr-solutions-architect-extrahop-1137394",
        "company": "ExtraHop",
        "position": "Sr Solutions Architect",
        "tags": ["python", "architecture", "infosec", "api"],
        "description": "<p>ExtraHop is hiring a <strong>Sr Solutions Architect</strong>.</p>",
        "location": "Worldwide / Remote",
        "apply_url": "https://remoteok.com/apply/1137394",
        "url": "https://remoteok.com/remote-jobs/1137394",
        "salary_min": 120000,
        "salary_max": 160000,
        "date": "2026-09-15T00:00:26+00:00",
    },
]

SAMPLE_REMOTIVE_RESPONSE = {
    "0-legal-notice": "Remotive API free tier",
    "job-count": 1,
    "jobs": [
        {
            "id": 2069746,
            "url": "https://remotive.com/remote-jobs/software-development/full-stack-engineer-2069746",
            "title": "Full-Stack Software Engineer",
            "company_name": "Mitre Media",
            "category": "Software Development",
            "tags": ["python", "react", "postgresql", "docker"],
            "job_type": "full_time",
            "publication_date": "2026-09-14T20:33:27",
            "candidate_required_location": "USA, Canada, Anywhere",
            "salary": "$170k - $200k",
            "description": "<div>We are seeking an experienced <em>Full-Stack Engineer</em>.</div>",
        }
    ],
}

SAMPLE_GREENHOUSE_RESPONSE = {
    "jobs": [
        {
            "id": 8175363,
            "title": "Senior Machine Learning Engineer",
            "company_name": "Coinbase",
            "absolute_url": "https://www.coinbase.com/careers/positions/8175363",
            "location": {"name": "Remote - US"},
            "updated_at": "2026-09-08T18:53:27-04:00",
            "application_deadline": "2026-11-30T23:59:59Z",
            "content": "<p>Build production AI platforms at Coinbase.</p>",
            "departments": [{"name": "Engineering"}, {"name": "Machine Learning"}],
        }
    ]
}

SAMPLE_LEVER_RESPONSE = [
    {
        "id": "09c9d0cd-f422-4138-a065-8d45e71d01a7",
        "text": "Backend Engineer (Payments)",
        "workplaceType": "remote",
        "applyUrl": "https://jobs.lever.co/fampay/09c9d0cd-apply",
        "hostedUrl": "https://jobs.lever.co/fampay/09c9d0cd",
        "categories": {
            "commitment": "Full Time",
            "location": "Bengaluru (Remote Eligible)",
            "team": "Engineering",
        },
        "descriptionPlain": "Build next-generation teen payment infrastructure.",
        "lists": [
            {
                "text": "What you will do",
                "content": "<li>Design microservices with Python and FastAPI.</li>",
            }
        ],
        "createdAt": 1785842845029,
    }
]


# =========================================================
# 1. RemoteOK Tests
# =========================================================

def test_remoteok_parse_and_metadata_filtering():
    source_id = uuid.uuid4()
    adapter = RemoteOKAdapter(source_id=source_id)

    parsed = adapter.parse(SAMPLE_REMOTEOK_RESPONSE)
    assert len(parsed) == 1
    assert parsed[0]["id"] == "1137394"
    assert parsed[0]["position"] == "Sr Solutions Architect"


def test_remoteok_normalization():
    source_id = uuid.uuid4()
    adapter = RemoteOKAdapter(source_id=source_id)

    raw_item = SAMPLE_REMOTEOK_RESPONSE[1]
    opp = adapter.normalize(raw_item)

    assert opp.source_id == source_id
    assert opp.external_id == "1137394"
    assert opp.title == "Sr Solutions Architect"
    assert opp.company == "ExtraHop"
    assert opp.remote is True
    assert opp.opportunity_type == "job"
    assert opp.experience_level == "senior"
    assert opp.salary_min == Decimal("120000")
    assert opp.salary_max == Decimal("160000")
    assert opp.currency == "USD"
    assert "Python" in opp.skills
    assert "ExtraHop is hiring a Sr Solutions Architect" in opp.description
    assert "[Source: RemoteOK" in opp.description


def test_remoteok_missing_optional_fields():
    source_id = uuid.uuid4()
    adapter = RemoteOKAdapter(source_id=source_id)

    minimal_item = {
        "id": "999",
        "position": "Junior Intern",
        "company": "Minimal Co",
    }
    opp = adapter.normalize(minimal_item)
    assert opp.external_id == "999"
    assert opp.opportunity_type == "internship"
    assert opp.experience_level == "intern"
    assert opp.salary_min is None
    assert opp.skills == []
    assert opp.remote is True


@pytest.mark.asyncio
async def test_remoteok_fetch_mocked():
    source_id = uuid.uuid4()
    adapter = RemoteOKAdapter(source_id=source_id)

    mock_resp = Response(
        status_code=200,
        json=SAMPLE_REMOTEOK_RESPONSE,
        request=httpx.Request("GET", "https://remoteok.com/api"),
    )
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        items = await adapter.run()
        assert len(items) == 1
        assert items[0]["company"] == "ExtraHop"


@pytest.mark.asyncio
async def test_remoteok_http_failure():
    source_id = uuid.uuid4()
    adapter = RemoteOKAdapter(source_id=source_id)

    mock_resp = Response(
        status_code=429,
        request=httpx.Request("GET", "https://remoteok.com/api"),
    )
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        with pytest.raises(RuntimeError) as exc_info:
            await adapter.run()
        assert "HTTP 429" in str(exc_info.value)


# =========================================================
# 2. Remotive Tests
# =========================================================

def test_remotive_parse():
    source_id = uuid.uuid4()
    adapter = RemotiveAdapter(source_id=source_id)

    parsed = adapter.parse(SAMPLE_REMOTIVE_RESPONSE)
    assert len(parsed) == 1
    assert parsed[0]["id"] == 2069746
    assert parsed[0]["title"] == "Full-Stack Software Engineer"


def test_remotive_normalization():
    source_id = uuid.uuid4()
    adapter = RemotiveAdapter(source_id=source_id)

    raw_item = SAMPLE_REMOTIVE_RESPONSE["jobs"][0]
    opp = adapter.normalize(raw_item)

    assert opp.source_id == source_id
    assert opp.external_id == "2069746"
    assert opp.title == "Full-Stack Software Engineer"
    assert opp.company == "Mitre Media"
    assert opp.remote is True
    assert opp.opportunity_type == "job"
    assert opp.salary_min == Decimal("170000")
    assert opp.salary_max == Decimal("200000")
    assert opp.currency == "USD"
    assert "Software Development" in opp.skills
    assert "Python" in opp.skills
    assert "[Source: Remotive" in opp.description


def test_remotive_missing_optional_fields():
    source_id = uuid.uuid4()
    adapter = RemotiveAdapter(source_id=source_id)

    minimal_item = {
        "id": 555,
        "title": "Remote Lead AI Scientist",
        "company_name": "AI Labs",
    }
    opp = adapter.normalize(minimal_item)
    assert opp.external_id == "555"
    assert opp.experience_level == "senior"
    assert opp.salary_min is None
    assert opp.remote is True


@pytest.mark.asyncio
async def test_remotive_fetch_mocked():
    source_id = uuid.uuid4()
    adapter = RemotiveAdapter(source_id=source_id)

    mock_resp = Response(
        status_code=200,
        json=SAMPLE_REMOTIVE_RESPONSE,
        request=httpx.Request("GET", "https://remotive.com/api/remote-jobs"),
    )
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        items = await adapter.run()
        assert len(items) == 1
        assert items[0]["id"] == 2069746


# =========================================================
# 3. Greenhouse Adapter Tests
# =========================================================

def test_greenhouse_board_token_parsing():
    assert extract_greenhouse_board_token("https://boards-api.greenhouse.io/v1/boards/coinbase/jobs") == "coinbase"
    assert extract_greenhouse_board_token("https://boards-api.greenhouse.io/v1/boards/twilio") == "twilio"
    assert extract_greenhouse_board_token("https://boards.greenhouse.io/samsara") == "samsara"
    assert extract_greenhouse_board_token("tower-research") == "tower-research"


def test_greenhouse_parse_and_normalize():
    source_id = uuid.uuid4()
    adapter = GreenhouseAdapter(source_id=source_id, base_url="https://boards-api.greenhouse.io/v1/boards/coinbase")

    parsed = adapter.parse(SAMPLE_GREENHOUSE_RESPONSE)
    assert len(parsed) == 1
    assert parsed[0]["id"] == 8175363

    raw_item = parsed[0]
    opp = adapter.normalize(raw_item)

    assert opp.source_id == source_id
    assert opp.external_id == "gh-coinbase-8175363"
    assert opp.title == "Senior Machine Learning Engineer"
    assert opp.company == "Coinbase"
    assert opp.remote is True
    assert opp.experience_level == "senior"
    assert "Machine Learning" in opp.skills
    assert "Engineering" in opp.skills
    assert opp.application_deadline is not None
    assert "[Source: Coinbase | ATS: Greenhouse]" in opp.description


def test_greenhouse_missing_optional_fields():
    source_id = uuid.uuid4()
    adapter = GreenhouseAdapter(source_id=source_id, base_url="coinbase")

    minimal = {
        "id": 12345,
        "title": "Software Intern",
    }
    opp = adapter.normalize(minimal)
    assert opp.external_id == "gh-coinbase-12345"
    assert opp.opportunity_type == "internship"
    assert opp.experience_level == "intern"
    assert opp.skills == []
    assert opp.company == "Coinbase"


@pytest.mark.asyncio
async def test_greenhouse_fetch_mocked():
    source_id = uuid.uuid4()
    adapter = GreenhouseAdapter(source_id=source_id, base_url="https://boards-api.greenhouse.io/v1/boards/coinbase")

    mock_resp = Response(
        status_code=200,
        json=SAMPLE_GREENHOUSE_RESPONSE,
        request=httpx.Request("GET", "https://boards-api.greenhouse.io/v1/boards/coinbase/jobs?content=true"),
    )
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        items = await adapter.run()
        assert len(items) == 1
        assert items[0]["id"] == 8175363


# =========================================================
# 4. Lever Adapter Tests
# =========================================================

def test_lever_company_id_parsing():
    assert extract_lever_company_id("https://api.lever.co/v0/postings/fampay?mode=json") == "fampay"
    assert extract_lever_company_id("https://jobs.lever.co/fampay") == "fampay"
    assert extract_lever_company_id("fampay") == "fampay"


def test_lever_parse_and_normalize():
    source_id = uuid.uuid4()
    adapter = LeverAdapter(source_id=source_id, base_url="https://jobs.lever.co/fampay")

    parsed = adapter.parse(SAMPLE_LEVER_RESPONSE)
    assert len(parsed) == 1
    assert parsed[0]["id"] == "09c9d0cd-f422-4138-a065-8d45e71d01a7"

    raw_item = parsed[0]
    opp = adapter.normalize(raw_item)

    assert opp.source_id == source_id
    assert opp.external_id == "lever-fampay-09c9d0cd-f422-4138-a065-8d45e71d01a7"
    assert opp.title == "Backend Engineer (Payments)"
    assert opp.company == "Fampay"
    assert opp.remote is True
    assert "Engineering" in opp.skills
    assert "Full Time" in opp.skills
    assert opp.published_at is not None
    assert "What you will do" in opp.description
    assert "[Source: Fampay | ATS: Lever]" in opp.description


def test_lever_missing_optional_fields():
    source_id = uuid.uuid4()
    adapter = LeverAdapter(source_id=source_id, base_url="fampay")

    minimal = {
        "id": "item-abc",
        "text": "Staff Architect",
    }
    opp = adapter.normalize(minimal)
    assert opp.external_id == "lever-fampay-item-abc"
    assert opp.experience_level == "senior"
    assert opp.published_at is None
    assert opp.skills == []


@pytest.mark.asyncio
async def test_lever_fetch_mocked():
    source_id = uuid.uuid4()
    adapter = LeverAdapter(source_id=source_id, base_url="fampay")

    mock_resp = Response(
        status_code=200,
        json=SAMPLE_LEVER_RESPONSE,
        request=httpx.Request("GET", "https://api.lever.co/v0/postings/fampay?mode=json"),
    )
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        items = await adapter.run()
        assert len(items) == 1
        assert items[0]["id"] == "09c9d0cd-f422-4138-a065-8d45e71d01a7"


# =========================================================
# 5. Registry Resolution Tests
# =========================================================

def test_adapter_registry_resolution_phase9():
    dummy_id = uuid.uuid4()

    # RemoteOK
    s_remoteok = Source(id=dummy_id, name="RemoteOK Feed", base_url="https://remoteok.com/api", type="job_portal")
    assert isinstance(resolve_adapter(s_remoteok), RemoteOKAdapter)

    # Remotive
    s_remotive = Source(id=dummy_id, name="Remotive Jobs", base_url="https://remotive.com/api/remote-jobs", type="job_portal")
    assert isinstance(resolve_adapter(s_remotive), RemotiveAdapter)

    # Greenhouse
    s_gh = Source(id=dummy_id, name="Coinbase Careers", base_url="https://boards-api.greenhouse.io/v1/boards/coinbase", type="company_career")
    res_gh = resolve_adapter(s_gh)
    assert isinstance(res_gh, GreenhouseAdapter)
    assert res_gh.board_token == "coinbase"

    # Lever
    s_lever = Source(id=dummy_id, name="FamPay Careers", base_url="https://jobs.lever.co/fampay", type="company_career")
    res_lever = resolve_adapter(s_lever)
    assert isinstance(res_lever, LeverAdapter)
    assert res_lever.company_id == "fampay"

    # Existing adapters preserved
    s_brabble = Source(id=dummy_id, name="Brabble Aggregator", base_url="https://brabble.ai/api", type="competition")
    assert resolve_adapter(s_brabble).__class__.__name__ == "BrabbleAdapter"

    s_hackclub = Source(id=dummy_id, name="Hack Club Events", base_url="https://hackathons.hackclub.com/api/events/upcoming", type="hackathon")
    assert resolve_adapter(s_hackclub).__class__.__name__ == "HackClubAdapter"

    s_theirstack = Source(id=dummy_id, name="TheirStack Tech Jobs", base_url="https://api.theirstack.com/v1", type="job_portal")
    assert resolve_adapter(s_theirstack).__class__.__name__ == "TheirStackAdapter"

    s_fallback = Source(id=dummy_id, name="General Portal", base_url="https://api.example.com", type="job_portal")
    assert resolve_adapter(s_fallback).__class__.__name__ == "JobOpportunitiesApiAdapter"


# =========================================================
# 6. Ingestion Service Lifecycle & Deduplication Tests
# =========================================================

@pytest.mark.asyncio
async def test_ingest_source_remoteok_lifecycle(db_session: AsyncSession):
    source = Source(
        id=uuid.uuid4(),
        name="RemoteOK Test",
        type="job_portal",
        base_url="https://remoteok.com/api",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    mock_id = f"mock-{uuid.uuid4().hex[:8]}"
    mock_payload = [
        {"legal": "Terms notice"},
        {
            "id": mock_id,
            "slug": f"remote-role-{mock_id}",
            "company": "Mock Test Org",
            "position": "Sr Solutions Architect",
            "tags": ["python", "architecture", "infosec", "api"],
            "description": "<p>Mock is hiring a <strong>Sr Solutions Architect</strong>.</p>",
            "location": "Worldwide / Remote",
            "apply_url": f"https://remoteok.com/apply/{mock_id}",
            "url": f"https://remoteok.com/remote-jobs/{mock_id}",
            "salary_min": 120000,
            "salary_max": 160000,
            "date": "2026-09-15T00:00:26+00:00",
        },
    ]

    mock_resp = Response(
        status_code=200,
        json=mock_payload,
        request=httpx.Request("GET", "https://remoteok.com/api"),
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp

        # 1st run -> created
        summary1 = await IngestionService.ingest_source(db_session, source.id)
        assert summary1.fetched == 1
        assert summary1.created == 1
        assert summary1.skipped == 0
        assert summary1.failed == 0

        # 2nd run -> skipped duplicate
        summary2 = await IngestionService.ingest_source(db_session, source.id)
        assert summary2.fetched == 1
        assert summary2.created == 0
        assert summary2.skipped == 1
        assert summary2.failed == 0

