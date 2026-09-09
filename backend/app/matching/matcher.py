from datetime import datetime, timezone
from typing import Any, List, Optional, Tuple

from app.matching.role_aliases import evaluate_role_match
from app.matching.schemas import MatchScoreBreakdown, Stage1RuleMatch
from app.matching.skill_aliases import evaluate_skills_overlap


def _extract_skills(opportunity: Any) -> List[str]:
    """Safely extract skill names list from opportunity object/model/dict."""
    skills_raw = getattr(opportunity, "skills", None)
    if skills_raw is None and isinstance(opportunity, dict):
        skills_raw = opportunity.get("skills", [])

    if not skills_raw:
        return []

    result = []
    for item in skills_raw:
        if isinstance(item, str):
            result.append(item)
        elif hasattr(item, "skill"):
            result.append(item.skill)
        elif isinstance(item, dict) and "skill" in item:
            result.append(item["skill"])
    return result


def evaluate_location_match(
    preferred_locations: Optional[List[str]],
    remote_preference: Optional[str],
    opp_location: Optional[str],
    opp_remote: bool,
) -> Tuple[float, bool, str]:
    """
    Evaluates location & remote compatibility according to the 15-point formula:
    - Match or remote acceptable: 15.0 pts
    - Mismatch: 0.0 pts
    - Unknown/unspecified location in opportunity: 7.5 pts (neutral)
    """
    clean_remote_pref = (remote_preference or "").lower().strip()

    # 1. User strictly requires remote
    if clean_remote_pref in ("required", "remote_only"):
        if opp_remote:
            return 15.0, True, "Remote opportunity satisfies required remote preference (15/15 pts)"
        return 0.0, False, f"On-site/hybrid location '{opp_location or 'Unknown'}' does not satisfy required remote preference (0/15 pts)"

    # 2. User strictly requires on-site
    if clean_remote_pref in ("no_remote", "onsite"):
        if opp_remote and not opp_location:
            return 0.0, False, "Remote opportunity does not satisfy on-site preference (0/15 pts)"

    # 3. Remote opportunity with flexible/any remote preference
    if opp_remote:
        return 15.0, True, "Remote opportunity matches flexible remote preference (15/15 pts)"

    # 4. On-site opportunity with no location restriction
    clean_pref_locs = [loc.strip() for loc in (preferred_locations or []) if loc and loc.strip()]
    if not clean_pref_locs:
        return 15.0, True, "No specific location constraint specified (full score: 15/15 pts)"

    # 5. On-site opportunity with unspecified location
    if not opp_location or not opp_location.strip():
        return 7.5, True, "Location unspecified in opportunity (neutral score: 7.5/15 pts)"

    # 6. Check geographical match against preferred locations
    clean_opp_loc = opp_location.lower().strip()
    for pref in clean_pref_locs:
        p_clean = pref.lower().strip()
        if p_clean in clean_opp_loc or clean_opp_loc in p_clean:
            return 15.0, True, f"Location '{opp_location}' matches preferred location '{pref}' (15/15 pts)"

    return 0.0, False, f"Location '{opp_location}' does not match preferred locations {clean_pref_locs} (0/15 pts)"


def evaluate_experience_match(
    experience_levels: Optional[List[str]],
    opp_experience: Optional[str],
    opp_title: str,
) -> Tuple[float, bool, str]:
    """
    Evaluates experience level compatibility according to the 10-point formula:
    - Match: 10.0 pts
    - Mismatch: 0.0 pts
    - Unspecified: 5.0 pts (neutral)
    """
    clean_exp_levels = [e.lower().strip() for e in (experience_levels or []) if e and e.strip()]
    if not clean_exp_levels:
        return 10.0, True, "No experience level restriction specified (full score: 10/10 pts)"

    clean_opp_exp = (opp_experience or "").lower().strip()

    # Try inferring from title if unspecified
    if not clean_opp_exp:
        title_lower = opp_title.lower()
        if any(k in title_lower for k in ["intern", "internship", "trainee", "co-op"]):
            clean_opp_exp = "intern"
        elif any(k in title_lower for k in ["junior", "entry", "associate", "graduate", "fresher"]):
            clean_opp_exp = "entry"
        elif any(k in title_lower for k in ["senior", "sr.", "sr ", "lead", "principal", "staff"]):
            clean_opp_exp = "senior"
        elif "mid" in title_lower:
            clean_opp_exp = "mid"

    if not clean_opp_exp:
        return 5.0, True, "Experience level unspecified in opportunity (neutral score: 5/10 pts)"

    EXP_SYNONYMS = {
        "junior": "entry",
        "entry": "entry",
        "fresher": "entry",
        "graduate": "entry",
        "intern": "intern",
        "internship": "intern",
        "mid": "mid",
        "mid-level": "mid",
        "intermediate": "mid",
        "senior": "senior",
        "sr": "senior",
        "lead": "senior",
        "principal": "senior",
        "staff": "senior",
    }

    norm_opp = EXP_SYNONYMS.get(clean_opp_exp, clean_opp_exp)
    norm_user_levels = {EXP_SYNONYMS.get(u, u) for u in clean_exp_levels}

    if norm_opp in norm_user_levels or clean_opp_exp in clean_exp_levels:
        return 10.0, True, f"Experience level '{opp_experience or clean_opp_exp}' matches preferences (10/10 pts)"

    return 0.0, False, f"Experience level '{opp_experience or clean_opp_exp}' does not match preferences {clean_exp_levels} (0/10 pts)"


def evaluate_type_match(
    preferred_types: Optional[List[str]],
    opp_type: str,
) -> Tuple[float, bool, str]:
    """
    Evaluates opportunity type compatibility according to the 10-point formula:
    - Match: 10.0 pts
    - Mismatch: 0.0 pts
    - Unspecified preference: 10.0 pts (full)
    """
    clean_preferred = [t.lower().strip() for t in (preferred_types or []) if t and t.strip()]
    if not clean_preferred:
        return 10.0, True, "No opportunity type restriction specified (full score: 10/10 pts)"

    clean_opp_type = (opp_type or "job").lower().strip()
    if clean_opp_type in clean_preferred:
        return 10.0, True, f"Opportunity type '{opp_type}' matches preferred types {clean_preferred} (10/10 pts)"

    return 0.0, False, f"Opportunity type '{opp_type}' does not match preferred types {clean_preferred} (0/10 pts)"


def evaluate_recency_score(
    published_at: Optional[datetime],
    now: Optional[datetime] = None,
) -> Tuple[float, str]:
    """
    Evaluates recency bonus according to the 5-point formula:
    - 0-2 days: 5.0 pts
    - 3-7 days: 4.0 pts
    - 8-14 days: 2.0 pts
    - 15+ days or unknown: 0.0 pts
    """
    if not published_at:
        return 0.0, "Publication date unknown (0/5 pts)"

    ref_now = now or datetime.now(timezone.utc)

    # Standardize to naive UTC for safe arithmetic
    if ref_now.tzinfo is not None:
        ref_now = ref_now.astimezone(timezone.utc).replace(tzinfo=None)
    if published_at.tzinfo is not None:
        pub = published_at.astimezone(timezone.utc).replace(tzinfo=None)
    else:
        pub = published_at

    age_days = (ref_now - pub).total_seconds() / 86400.0
    if age_days < 0:
        age_days = 0.0

    if age_days <= 2.0:
        return 5.0, f"Published recently ({age_days:.1f}d ago: 5/5 pts)"
    elif age_days <= 7.0:
        return 4.0, f"Published within past week ({age_days:.1f}d ago: 4/5 pts)"
    elif age_days <= 14.0:
        return 2.0, f"Published within 2 weeks ({age_days:.1f}d ago: 2/5 pts)"
    else:
        return 0.0, f"Published over 14 days ago ({age_days:.1f}d ago: 0/5 pts)"


def calculate_match(
    opportunity: Any,
    preferences: Any,
    now: Optional[datetime] = None,
) -> Stage1RuleMatch:
    """
    Calculate pure, deterministic Stage-1 match score (0-100) between an Opportunity and UserPreferences.
    """
    opp_title = getattr(opportunity, "title", "") or ""
    opp_description = getattr(opportunity, "description", "") or ""
    opp_type = getattr(opportunity, "opportunity_type", "job") or "job"
    opp_location = getattr(opportunity, "location", None)
    opp_remote = bool(getattr(opportunity, "remote", False))
    opp_exp = getattr(opportunity, "experience_level", None)
    opp_published_at = getattr(opportunity, "published_at", None)
    opp_skills = _extract_skills(opportunity)

    target_roles = getattr(preferences, "target_roles", None)
    target_skills = getattr(preferences, "target_skills", None)
    preferred_locations = getattr(preferences, "preferred_locations", None)
    experience_levels = getattr(preferences, "experience_levels", None)
    opportunity_types = getattr(preferences, "opportunity_types", None)
    remote_preference = getattr(preferences, "remote_preference", None)
    min_score = getattr(preferences, "minimum_match_score", 70)
    if min_score is None:
        min_score = 70

    # 1. Role Match (30 pts)
    role_score, role_match, role_reason = evaluate_role_match(target_roles, opp_title)

    # 2. Skill Overlap (30 pts)
    skills_score, matched_skills, missing_skills, skills_reason = evaluate_skills_overlap(
        target_skills, opp_skills, opp_title, opp_description
    )

    # 3. Location/Remote Compatibility (15 pts)
    loc_score, loc_match, loc_reason = evaluate_location_match(
        preferred_locations, remote_preference, opp_location, opp_remote
    )

    # 4. Experience Level Compatibility (10 pts)
    exp_score, exp_match, exp_reason = evaluate_experience_match(
        experience_levels, opp_exp, opp_title
    )

    # 5. Opportunity Type Compatibility (10 pts)
    type_score, type_match, type_reason = evaluate_type_match(
        opportunity_types, opp_type
    )

    # 6. Recency Bonus (5 pts)
    recency_score, recency_reason = evaluate_recency_score(opp_published_at, now=now)

    total_score = round(
        role_score + skills_score + loc_score + exp_score + type_score + recency_score, 2
    )

    breakdown = MatchScoreBreakdown(
        role_score=role_score,
        skills_score=skills_score,
        location_score=loc_score,
        experience_score=exp_score,
        type_score=type_score,
        recency_score=recency_score,
    )

    reasons = [
        role_reason,
        skills_reason,
        loc_reason,
        exp_reason,
        type_reason,
        recency_reason,
    ]

    stage_2_eligible = total_score >= float(min_score)

    return Stage1RuleMatch(
        total_score=total_score,
        score_breakdown=breakdown,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        role_match=role_match,
        location_match=loc_match,
        experience_match=exp_match,
        type_match=type_match,
        reasons=reasons,
        stage_2_eligible=stage_2_eligible,
    )

