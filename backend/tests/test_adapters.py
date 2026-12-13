import uuid
from decimal import Decimal
import httpx
import pytest
from httpx import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.source import Source
from app.ingestion.adapters.brabble import BrabbleAdapter
from app.ingestion.adapters.hack_club import HackClubAdapter
from app.ingestion.adapters.job_opportunities_api import JobOpportunitiesApiAdapter
from app.ingestion.adapters.registry import ADAPTER_REGISTRY, resolve_adapter
from app.ingestion.adapters.theirstack import TheirStackAdapter
from app.services.ingestion_service import IngestionService


SAMPLE_BRABBLE_ITEM = {
    "id": "brabble-hack-101",
    "title": "Global AI & Web3 Hackathon 2026",
    "organiser": "TechFest Foundation",
    "platform": "Unstop",
    "kind": "hackathon",
    "type": "hackathon",
    "mode": "online",
    "city": "Bengaluru",
    "deadline": "2026-10-15T23:59:59Z",
    "published_at": "2026-09-01T00:00:00Z",
    "url": "https://unstop.com/hackathons/global-ai-web3-hackathon",
    "shareUrl": "https://brabble.ai/listing/brabble-hack-101",
    "prize": "₹5,00,000",
    "fee": "Free",
    "eligibility": "College students & recent graduates",
    "team": "1-4 members",
    "tags": ["AI", "Python", "Machine Learning", "FastAPI"],
    "description": "Build innovative solutions combining Generative AI and decentralized tech.",
}

SAMPLE_HACK_CLUB_ITEM = {
    "id": "hc-event-202",
    "name": "Hack Club Summer Jam",
    "organizer": "Hack Club Bangalore",
    "virtual": True,
    "location": "Online",
    "start": "2026-09-20T10:00:00Z",
    "end": "2026-09-22T18:00:00Z",
    "website": "https://summerjam.hackclub.com",
    "description": "A 48-hour student hackathon celebrating open-source development.",
    "skills": ["Python", "JavaScript", "Open Source"],
}

SAMPLE_THEIRSTACK_ITEM = {
    "id": "ts-job-303",
    "job_title": "Full Stack AI Engineer",
    "company_name": "Nova Intelligence",
    "url": "https://novaintelligence.com/careers/ai-eng",
    "location": "Remote",
    "remote": True,
    "date_posted": "2026-09-10T12:00:00Z",
    "description": "Join our fast-growing AI team to build autonomous workflows.",
    "technologies": ["Python", "FastAPI", "PostgreSQL", "Docker", "React"],
    "min_salary": 90000,
    "max_salary": 140000,
    "currency": "USD",
}


# =========================================================
# 1. Brabble Adapter Tests
# =========================================================

def test_brabble_parse_and_normalize():
    source_id = uuid.uuid4()
    adapter = BrabbleAdapter(source_id=source_id, base_url="https://brabble.ai/api")
    
    parsed = adapter.parse({"listings": [SAMPLE_BRABBLE_ITEM]})
    assert len(parsed) == 1

    opp = adapter.normalize(parsed[0])
    assert opp.source_id == source_id
    assert opp.external_id == "brabble-hack-101"
    assert opp.title == "Global AI & Web3 Hackathon 2026"
    assert "TechFest Foundation (Unstop)" in opp.company
    assert opp.opportunity_type == "hackathon"
    assert opp.remote is True
    assert opp.location == "Bengaluru"
    assert opp.url == "https://unstop.com/hackathons/global-ai-web3-hackathon"
    assert "Unstop" in opp.description
    assert "₹5,00,000" in opp.description
    assert "Python" in opp.skills
    assert opp.application_deadline is not None


def test_brabble_missing_optional_fields():
    source_id = uuid.uuid4()
    adapter = BrabbleAdapter(source_id=source_id)

    sparse_item = {
        "id": "brabble-sparse-01",
        "title": "Autonomous Coding Challenge",
        "url": "https://example.com/challenge",
    }

    opp = adapter.normalize(sparse_item)
    assert opp.title == "Autonomous Coding Challenge"
    assert opp.company is None
    assert opp.opportunity_type in ("competition", "hackathon")
    assert opp.application_deadline is None
    assert opp.location is None


@pytest.mark.asyncio
async def test_brabble_fetch_mocked(monkeypatch):
    source_id = uuid.uuid4()
    adapter = BrabbleAdapter(source_id=source_id, api_key="dummy-key")
    req = httpx.Request("GET", "https://brabble.ai/api/listings")

    async def mock_get(*args, **kwargs):
        return Response(200, json={"listings": [SAMPLE_BRABBLE_ITEM]}, request=req)

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    data = await adapter.fetch()
    assert "listings" in data
    assert len(data["listings"]) == 1


@pytest.mark.asyncio
async def test_brabble_fetch_401_error(monkeypatch):
    source_id = uuid.uuid4()
    adapter = BrabbleAdapter(source_id=source_id)
    req = httpx.Request("GET", "https://brabble.ai/api/listings")

    async def mock_get(*args, **kwargs):
        return Response(401, json={"detail": "Invalid API key"}, request=req)

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    with pytest.raises(RuntimeError) as exc:
        await adapter.fetch()
    assert "401" in str(exc.value)


@pytest.mark.asyncio
async def test_brabble_fetch_429_rate_limit(monkeypatch):
    source_id = uuid.uuid4()
    adapter = BrabbleAdapter(source_id=source_id)
    req = httpx.Request("GET", "https://brabble.ai/api/listings")

    async def mock_get(*args, **kwargs):
        return Response(429, json={"detail": "Rate limit exceeded"}, request=req)

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    with pytest.raises(RuntimeError) as exc:
        await adapter.fetch()
    assert "429" in str(exc.value)


# =========================================================
# 2. Hack Club Adapter Tests
# =========================================================

def test_hack_club_parse_and_normalize():
    source_id = uuid.uuid4()
    adapter = HackClubAdapter(source_id=source_id)

    parsed = adapter.parse([SAMPLE_HACK_CLUB_ITEM])
    assert len(parsed) == 1

    opp = adapter.normalize(parsed[0])
    assert opp.source_id == source_id
    assert opp.external_id == "hc-event-202"
    assert opp.title == "Hack Club Summer Jam"
    assert "Hack Club" in opp.company
    assert opp.opportunity_type == "hackathon"
    assert opp.remote is True
    assert opp.url == "https://summerjam.hackclub.com"
    assert "Hackathon" in opp.skills


def test_hack_club_missing_fields():
    source_id = uuid.uuid4()
    adapter = HackClubAdapter(source_id=source_id)

    sparse = {
        "name": "Weekend Game Jam",
    }
    opp = adapter.normalize(sparse)
    assert opp.title == "Weekend Game Jam"
    assert opp.opportunity_type == "hackathon"
    assert opp.company == "Hack Club Community"


@pytest.mark.asyncio
async def test_hack_club_fetch_mocked(monkeypatch):
    source_id = uuid.uuid4()
    adapter = HackClubAdapter(source_id=source_id)
    req = httpx.Request("GET", "https://events.hackclub.com/api/events")

    async def mock_get(*args, **kwargs):
        return Response(200, json=[SAMPLE_HACK_CLUB_ITEM], request=req)

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    data = await adapter.fetch()
    assert isinstance(data, list)
    assert len(data) == 1


# =========================================================
# 3. TheirStack Adapter Tests
# =========================================================

def test_theirstack_parse_and_normalize():
    source_id = uuid.uuid4()
    adapter = TheirStackAdapter(source_id=source_id)

    parsed = adapter.parse({"data": [SAMPLE_THEIRSTACK_ITEM]})
    assert len(parsed) == 1

    opp = adapter.normalize(parsed[0])
    assert opp.title == "Full Stack AI Engineer"
    assert opp.company == "Nova Intelligence"
    assert opp.remote is True
    assert opp.opportunity_type == "job"
    assert "Python" in opp.skills
    assert "FastAPI" in opp.skills
    assert opp.salary_min == Decimal("90000")
    assert opp.salary_max == Decimal("140000")
    assert opp.currency == "USD"


@pytest.mark.asyncio
async def test_theirstack_graceful_when_no_api_key():
    source_id = uuid.uuid4()
    adapter = TheirStackAdapter(source_id=source_id, api_key=None)

    data = await adapter.fetch()
    assert data == {"data": []}
    assert adapter.parse(data) == []


# =========================================================
# 4. Registry & Multi-Source Ingestion Tests
# =========================================================

def test_adapter_registry_resolution():
    s_brabble = Source(id=uuid.uuid4(), name="Brabble Hackathons", type="hackathon", base_url="https://brabble.ai/api")
    s_hackclub = Source(id=uuid.uuid4(), name="Hack Club Events", type="hackathon", base_url="https://events.hackclub.com/api")
    s_theirstack = Source(id=uuid.uuid4(), name="TheirStack Job Feed", type="job_portal", base_url="https://api.theirstack.com/v1")
    s_default = Source(id=uuid.uuid4(), name="General Tech Board", type="job_portal", base_url="https://api.jobopportunitiesapi.org")

    assert isinstance(resolve_adapter(s_brabble), BrabbleAdapter)
    assert isinstance(resolve_adapter(s_hackclub), HackClubAdapter)
    assert isinstance(resolve_adapter(s_theirstack), TheirStackAdapter)
    assert isinstance(resolve_adapter(s_default), JobOpportunitiesApiAdapter)


@pytest.mark.asyncio
async def test_ingest_source_brabble_lifecycle(db_session: AsyncSession, monkeypatch):
    source_id = uuid.uuid4()
    source = Source(
        id=source_id,
        name="Brabble Contests",
        type="competition",
        base_url="https://brabble.ai/api",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    async def mock_fetch(self):
        return {"listings": [SAMPLE_BRABBLE_ITEM]}

    monkeypatch.setattr(BrabbleAdapter, "fetch", mock_fetch)

    summary = await IngestionService.ingest_source(db_session, source_id)
    assert summary.source_id == source_id
    assert summary.fetched == 1
    assert summary.created == 1
    assert summary.failed == 0


@pytest.mark.asyncio
async def test_ingest_source_failure_isolation(db_session: AsyncSession, monkeypatch):
    source_id = uuid.uuid4()
    source = Source(
        id=source_id,
        name="Hack Club High Schools",
        type="hackathon",
        base_url="https://events.hackclub.com/api",
        active=True,
    )
    db_session.add(source)
    await db_session.flush()

    # Mix 1 valid item and 1 invalid item that raises during normalization
    async def mock_fetch(self):
        return [SAMPLE_HACK_CLUB_ITEM, {"id": "invalid_item_triggering_error"}]

    original_normalize = HackClubAdapter.normalize

    def mock_normalize(self, raw_item):
        if raw_item.get("id") == "invalid_item_triggering_error":
            raise ValueError("Forced normalization defect for testing failure isolation")
        return original_normalize(self, raw_item)

    monkeypatch.setattr(HackClubAdapter, "fetch", mock_fetch)
    monkeypatch.setattr(HackClubAdapter, "normalize", mock_normalize)

    summary = await IngestionService.ingest_source(db_session, source_id)
    assert summary.fetched == 2
    assert summary.valid == 1
    assert summary.created == 1
    assert summary.failed == 1  # Defective item isolated without failing the valid item!
