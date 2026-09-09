from typing import Any, Dict

SYSTEM_PROMPT = """You are an expert AI Career Evaluator in the Opportunity Radar system.
Your task is to evaluate the semantic relevance, technical stack alignment, seniority fit, and actionable urgency of a specific career opportunity for a user with defined career preferences.

Hard constraints:
1. Ground all reasoning in the provided opportunity description and user preferences.
2. DO NOT hallucinate prerequisites or requirements not stated or implied in the text.
3. If an attribute (such as application deadline, salary, or experience level) is unspecified in the opportunity, report "unknown" or neutral concerns rather than inventing details.
4. Output MUST strictly conform to the requested JSON schema.
5. Provide concise key_reasons and concerns (1-2 sentences each).

Schema definitions:
- relevance_score: integer from 0 to 100.
- recommendation: one of ["strong_match", "good_match", "borderline", "not_recommended"]
- confidence: float between 0.0 and 1.0.
- matched_requirements: list of strings (candidate preferences or skills clearly satisfied by the job).
- missing_requirements: list of strings (candidate target skills or preferences not present or missing in the job).
- key_reasons: list of concise bullet points explaining why this is or isn't a fit.
- concerns: list of any risks, ambiguities, or red flags (e.g. strict location requirements, unstated tech stack).
- application_urgency: one of ["low", "medium", "high", "unknown"] based on stated deadlines or role demand.
"""


def build_evaluation_prompt(user_data: Dict[str, Any], opp_data: Dict[str, Any]) -> str:
    """Build structured plain-text prompt without database internal IDs."""
    salary_min = opp_data.get("salary_min")
    salary_max = opp_data.get("salary_max")
    currency = opp_data.get("currency") or ""
    compensation = (
        f"{currency} {salary_min} - {salary_max}".strip()
        if (salary_min is not None or salary_max is not None)
        else "Unspecified"
    )

    return f"""Please evaluate this candidate-opportunity pair:

### User Preferences:
- Target Roles: {user_data.get("target_roles") or "Unspecified"}
- Target Skills: {user_data.get("target_skills") or "Unspecified"}
- Preferred Locations: {user_data.get("preferred_locations") or "Unspecified"}
- Experience Levels: {user_data.get("experience_levels") or "Unspecified"}
- Opportunity Types: {user_data.get("opportunity_types") or "Unspecified"}
- Remote Preference: {user_data.get("remote_preference") or "Unspecified"}

### Opportunity Details:
- Title: {opp_data.get("title")}
- Company: {opp_data.get("company") or "Unspecified"}
- Type: {opp_data.get("opportunity_type")}
- Location: {opp_data.get("location") or "Unspecified"}
- Remote: {"Yes" if opp_data.get("remote") else "No"}
- Experience Level: {opp_data.get("experience_level") or "Unspecified"}
- Extracted Skills: {opp_data.get("skills") or []}
- Application Deadline: {opp_data.get("application_deadline") or "Unspecified"}
- Published At: {opp_data.get("published_at") or "Unspecified"}
- Compensation: {compensation}

### Opportunity Description:
{opp_data.get("description") or "No detailed description provided."}

Respond ONLY with a valid JSON object matching the requested schema.
"""

