import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Optional
from uuid import UUID

from app.db.models.opportunity import VALID_OPPORTUNITY_TYPES
from app.schemas.opportunity import OpportunityCreate
from app.services.opportunity_service import compute_content_hash, normalize_url


def infer_opportunity_type(title: str, category: Optional[str] = None) -> str:
    """
    Deterministic rule-based opportunity type inference.
    Checks title and category keywords without requiring an LLM.
    """
    text = f"{title or ''} {category or ''}".lower()

    # 1. Internship patterns (English & German terms)
    if re.search(r"\b(intern|internship|interns|trainee|werkstudent|praktikant|praktikum|co-op)\b", text):
        return "internship"

    # 2. Hackathon patterns
    if re.search(r"\b(hackathon|hack-day|datathon|gamejam)\b", text):
        return "hackathon"

    # 3. Competition / Challenge patterns
    if re.search(r"\b(competition|contest|challenge|bounty)\b", text):
        return "competition"

    # 4. Fellowship patterns
    if re.search(r"\b(fellowship|fellow|postdoc|residency)\b", text):
        return "fellowship"

    # 5. Scholarship patterns
    if re.search(r"\b(scholarship|grant|bursary)\b", text):
        return "scholarship"

    # Default to standard job
    return "job"


def parse_datetime_iso(dt_str: Optional[str]) -> Optional[datetime]:
    """Parse ISO 8601 string into naive UTC datetime for PostgreSQL."""
    if not dt_str or not isinstance(dt_str, str):
        return None
    try:
        # Standard ISO parser
        cleaned = dt_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    except (ValueError, TypeError):
        return None


def normalize_job_opportunities_api_item(item: dict, source_id: UUID) -> OpportunityCreate:
    """
    Map raw item from Job Opportunities API (https://api.jobopportunitiesapi.org)
    into our Canonical OpportunityCreate Pydantic model.
    """
    if not isinstance(item, dict):
        raise ValueError("Item must be a dictionary")

    external_id = str(item.get("id")) if item.get("id") is not None else None
    raw_title = item.get("title")
    if not raw_title or not str(raw_title).strip():
        raw_title = "Untitled Opportunity"
    title = str(raw_title).strip()

    company = item.get("company") or item.get("company_slug")
    if company:
        company = str(company).strip()
    else:
        company = None

    description = item.get("description")
    if description:
        description = str(description).strip()
    else:
        description = None

    raw_url = item.get("apply_url") or (
        f"https://api.jobopportunitiesapi.org/public/jobs/{external_id}" if external_id else None
    )
    if not raw_url:
        raw_url = "https://jobopportunitiesapi.org"
    cleaned_url = normalize_url(str(raw_url))

    category = str(item.get("category")).strip() if item.get("category") else None
    opp_type = infer_opportunity_type(title, category)
    if opp_type not in VALID_OPPORTUNITY_TYPES:
        opp_type = "job"

    location = item.get("location") or item.get("city")
    if location:
        location = str(location).strip()
    else:
        location = None

    # Remote detection
    remote_val = str(item.get("remote", "")).lower()
    remote = remote_val in ("remote", "hybrid", "any", "true", "yes")

    # Experience level / Seniority
    seniority = item.get("seniority")
    experience_level = str(seniority).lower().strip() if seniority else None

    # Published at
    published_at = parse_datetime_iso(item.get("posted_at") or item.get("first_seen_at"))

    # Status mapping
    status_raw = str(item.get("status", "live")).lower()
    status = "active" if status_raw in ("live", "active", "open") else ("closed" if status_raw in ("closed", "expired") else "active")

    # Salary fields (if present in API)
    salary_min: Optional[Decimal] = None
    salary_max: Optional[Decimal] = None
    if item.get("salary_min") is not None:
        try:
            salary_min = Decimal(str(item["salary_min"]))
        except InvalidOperation:
            salary_min = None
    if item.get("salary_max") is not None:
        try:
            salary_max = Decimal(str(item["salary_max"]))
        except InvalidOperation:
            salary_max = None
    currency = str(item.get("currency")).upper() if item.get("currency") else None

    # Skills extraction from category/tags
    skills = []
    if category and category not in skills:
        skills.append(category)

    # Compute deterministic content hash
    content_hash = compute_content_hash(title, company, description)

    return OpportunityCreate(
        source_id=source_id,
        external_id=external_id,
        title=title,
        company=company,
        description=description,
        url=cleaned_url,
        opportunity_type=opp_type,
        location=location,
        remote=remote,
        experience_level=experience_level,
        application_deadline=None,
        published_at=published_at,
        salary_min=salary_min,
        salary_max=salary_max,
        currency=currency,
        status=status,
        skills=skills,
        content_hash=content_hash,
    )

