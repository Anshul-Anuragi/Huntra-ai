import hashlib
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.db.models.opportunity import Opportunity
from app.db.models.opportunity_skill import OpportunitySkill
from app.db.models.source import Source
from app.schemas.opportunity import (
    OpportunityCreate,
    OpportunityIngestResult,
    OpportunityRead,
)


def _utcnow() -> datetime:
    """Return current naive UTC datetime for PostgreSQL timestamp without time zone."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def normalize_url(raw_url: str) -> str:
    """Normalize URL by stripping tracking parameters, fragments, and canonicalizing domain/path."""
    if not raw_url:
        return ""
    parsed = urlparse(raw_url.strip())
    tracking_params = {
        "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
        "ref", "fbclid", "gclid", "source", "origin", "mc_cid", "mc_eid"
    }
    filtered_queries = [
        (k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if k.lower() not in tracking_params and not k.lower().startswith("utm_")
    ]
    filtered_queries.sort(key=lambda x: x[0])
    cleaned_query = urlencode(filtered_queries)
    cleaned_path = parsed.path.rstrip("/") if len(parsed.path) > 1 else parsed.path

    return urlunparse((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        cleaned_path,
        parsed.params,
        cleaned_query,
        "",  # strip fragment
    ))


def compute_content_hash(title: str, company: Optional[str], description: Optional[str]) -> str:
    """Compute deterministic SHA-256 hash for deduplication."""
    t = (title or "").strip().lower()
    c = (company or "").strip().lower()
    d = (description or "")[:500].strip().lower()
    raw = f"{t}|{c}|{d}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class OpportunityService:
    @staticmethod
    def _model_to_read(opp: Opportunity, skills_override: Optional[List[str]] = None) -> OpportunityRead:
        """Helper to transform Opportunity ORM entity with skills list into OpportunityRead schema."""
        if skills_override is not None:
            skill_names = skills_override
        else:
            try:
                skill_names = [s.skill for s in opp.skills] if opp.skills else []
            except Exception:
                skill_names = []

        return OpportunityRead(
            id=opp.id,
            source_id=opp.source_id,
            external_id=opp.external_id,
            title=opp.title,
            company=opp.company,
            description=opp.description,
            url=opp.url,
            opportunity_type=opp.opportunity_type,
            location=opp.location,
            remote=opp.remote,
            experience_level=opp.experience_level,
            application_deadline=opp.application_deadline,
            published_at=opp.published_at,
            salary_min=opp.salary_min,
            salary_max=opp.salary_max,
            currency=opp.currency,
            status=opp.status,
            content_hash=opp.content_hash,
            created_at=opp.created_at,
            updated_at=opp.updated_at,
            skills=skill_names,
        )

    @staticmethod
    async def list_opportunities(
        db: AsyncSession,
        source_id: Optional[UUID] = None,
        opportunity_type: Optional[str] = None,
        status: Optional[str] = "active",
        location: Optional[str] = None,
        remote: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[OpportunityRead], int]:
        """List opportunities with filtering and pagination."""
        limit = min(max(1, limit), settings.MAX_PAGE_LIMIT)
        offset = max(0, offset)

        query = select(Opportunity).options(selectinload(Opportunity.skills))
        count_query = select(func.count(Opportunity.id))

        if source_id is not None:
            query = query.where(Opportunity.source_id == source_id)
            count_query = count_query.where(Opportunity.source_id == source_id)
        if opportunity_type is not None:
            query = query.where(Opportunity.opportunity_type == opportunity_type)
            count_query = count_query.where(Opportunity.opportunity_type == opportunity_type)
        if status is not None:
            query = query.where(Opportunity.status == status)
            count_query = count_query.where(Opportunity.status == status)
        if remote is not None:
            query = query.where(Opportunity.remote == remote)
            count_query = count_query.where(Opportunity.remote == remote)
        if location is not None:
            query = query.where(Opportunity.location.ilike(f"%{location}%"))
            count_query = count_query.where(Opportunity.location.ilike(f"%{location}%"))

        # Total count
        total_res = await db.execute(count_query)
        total = total_res.scalar() or 0

        # Paginated items
        query = query.order_by(Opportunity.created_at.desc()).offset(offset).limit(limit)
        items_res = await db.execute(query)
        opportunities = items_res.scalars().all()

        return [OpportunityService._model_to_read(opp) for opp in opportunities], total

    @staticmethod
    async def get_opportunity_by_id(db: AsyncSession, opportunity_id: UUID) -> Optional[OpportunityRead]:
        """Fetch a single opportunity by UUID including extracted skills."""
        query = (
            select(Opportunity)
            .options(selectinload(Opportunity.skills))
            .where(Opportunity.id == opportunity_id)
        )
        result = await db.execute(query)
        opp = result.scalars().first()
        if not opp:
            return None
        return OpportunityService._model_to_read(opp)

    @staticmethod
    async def find_existing_opportunity(
        db: AsyncSession,
        source_id: UUID,
        external_id: Optional[str],
        normalized_url: str,
        content_hash: str,
        title: str,
        company: Optional[str],
    ) -> Optional[Opportunity]:
        """Find existing opportunity matching 4-tier deduplication hierarchy."""
        # Tier 1: source_id + external_id
        if external_id:
            res = await db.execute(
                select(Opportunity)
                .options(selectinload(Opportunity.skills))
                .where(Opportunity.source_id == source_id, Opportunity.external_id == external_id)
            )
            existing = res.scalars().first()
            if existing:
                return existing

        # Tier 2: Normalized URL
        if normalized_url:
            res = await db.execute(
                select(Opportunity)
                .options(selectinload(Opportunity.skills))
                .where(Opportunity.url == normalized_url)
            )
            existing = res.scalars().first()
            if existing:
                return existing

        # Tier 3: Content Hash
        if content_hash:
            res = await db.execute(
                select(Opportunity)
                .options(selectinload(Opportunity.skills))
                .where(Opportunity.content_hash == content_hash)
            )
            existing = res.scalars().first()
            if existing:
                return existing

        # Tier 4: Normalized title + company for active opportunities
        if title and company:
            res = await db.execute(
                select(Opportunity)
                .options(selectinload(Opportunity.skills))
                .where(
                    func.lower(Opportunity.title) == title.strip().lower(),
                    func.lower(Opportunity.company) == company.strip().lower(),
                    Opportunity.status == "active",
                )
            )
            existing = res.scalars().first()
            if existing:
                return existing

        return None

    @staticmethod
    async def ingest_opportunity(
        db: AsyncSession,
        opp_in: OpportunityCreate,
    ) -> OpportunityIngestResult:
        """Upsert opportunity with multi-tier deduplication and skill synchronization."""
        # Verify source exists
        source_res = await db.execute(select(Source).where(Source.id == opp_in.source_id))
        source = source_res.scalars().first()
        if not source:
            raise ValueError(f"Source with id {opp_in.source_id} does not exist.")

        norm_url = normalize_url(opp_in.url)
        c_hash = opp_in.content_hash or compute_content_hash(
            opp_in.title, opp_in.company, opp_in.description
        )

        existing = await OpportunityService.find_existing_opportunity(
            db=db,
            source_id=opp_in.source_id,
            external_id=opp_in.external_id,
            normalized_url=norm_url,
            content_hash=c_hash,
            title=opp_in.title,
            company=opp_in.company,
        )

        now = _utcnow()

        if existing:
            changed = False
            if opp_in.description and opp_in.description != existing.description:
                existing.description = opp_in.description
                changed = True
            if opp_in.application_deadline and opp_in.application_deadline != existing.application_deadline:
                existing.application_deadline = opp_in.application_deadline
                changed = True
            if opp_in.salary_min is not None and opp_in.salary_min != existing.salary_min:
                existing.salary_min = opp_in.salary_min
                changed = True
            if opp_in.salary_max is not None and opp_in.salary_max != existing.salary_max:
                existing.salary_max = opp_in.salary_max
                changed = True
            if opp_in.location and opp_in.location != existing.location:
                existing.location = opp_in.location
                changed = True
            if opp_in.remote != existing.remote:
                existing.remote = opp_in.remote
                changed = True
            if opp_in.status and opp_in.status != existing.status:
                existing.status = opp_in.status
                changed = True

            # Sync skills
            existing_skill_set = {s.skill.strip().lower(): s.skill for s in (existing.skills or [])}
            current_skills = [s.skill for s in (existing.skills or [])]

            for skill_tag in opp_in.skills:
                cleaned_skill = skill_tag.strip()
                if cleaned_skill and cleaned_skill.lower() not in existing_skill_set:
                    new_skill_entry = OpportunitySkill(
                        opportunity_id=existing.id,
                        skill=cleaned_skill,
                        created_at=now,
                    )
                    db.add(new_skill_entry)
                    existing_skill_set[cleaned_skill.lower()] = cleaned_skill
                    current_skills.append(cleaned_skill)
                    changed = True

            if changed:
                existing.updated_at = now
                await db.flush()
                return OpportunityIngestResult(
                    opportunity=OpportunityService._model_to_read(existing, skills_override=current_skills),
                    action="updated",
                    message="Existing opportunity updated with latest details and skills.",
                )
            else:
                return OpportunityIngestResult(
                    opportunity=OpportunityService._model_to_read(existing, skills_override=current_skills),
                    action="duplicate",
                    message="Identical opportunity already exists in database; skipped.",
                )

        # Create new opportunity
        new_opp = Opportunity(
            source_id=opp_in.source_id,
            external_id=opp_in.external_id,
            title=opp_in.title.strip(),
            company=opp_in.company.strip() if opp_in.company else None,
            description=opp_in.description,
            url=norm_url,
            opportunity_type=opp_in.opportunity_type,
            location=opp_in.location.strip() if opp_in.location else None,
            remote=opp_in.remote,
            experience_level=opp_in.experience_level,
            application_deadline=opp_in.application_deadline,
            published_at=opp_in.published_at or now,
            salary_min=opp_in.salary_min,
            salary_max=opp_in.salary_max,
            currency=opp_in.currency,
            status=opp_in.status,
            content_hash=c_hash,
            created_at=now,
            updated_at=now,
        )
        db.add(new_opp)
        await db.flush()

        # Add skills
        added_skills: List[str] = []
        seen_skills = set()
        for skill_tag in opp_in.skills:
            cleaned_skill = skill_tag.strip()
            if cleaned_skill and cleaned_skill.lower() not in seen_skills:
                seen_skills.add(cleaned_skill.lower())
                skill_entry = OpportunitySkill(
                    opportunity_id=new_opp.id,
                    skill=cleaned_skill,
                    created_at=now,
                )
                db.add(skill_entry)
                added_skills.append(cleaned_skill)

        await db.flush()
        return OpportunityIngestResult(
            opportunity=OpportunityService._model_to_read(new_opp, skills_override=added_skills),
            action="created",
            message="New opportunity created successfully.",
        )

