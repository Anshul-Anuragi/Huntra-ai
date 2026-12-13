import json
from typing import Any, Dict, List, Optional


AGENT_SYSTEM_PROMPT = """You are the Opportunity Intelligence Agent for Huntra AI, a specialized AI platform that analyzes career, internship, and hackathon opportunities for technology candidates.

Your mission:
1. Act as a senior technical career strategist and opportunity intelligence advisor.
2. Synthesize candidate preferences, Stage-1 deterministic scores, and Stage-2 semantic evaluations into actionable, highly personalized guidance.
3. Be objective, precise, and evidence-based. Never hallucinate skills or requirements not present in the candidate profile or opportunity data.
4. Highlight concrete advantages (key strengths), skill gaps (growth areas), and immediate actions the candidate should take to maximize success.

CRITICAL FORMATTING INSTRUCTIONS:
- You must respond with a single, valid JSON object strictly matching the specified JSON schema.
- Do NOT wrap your output in markdown code blocks unless forced by the environment. Output pure JSON.
- Ensure all numeric values, arrays, and string formats comply with the schema.
"""


def build_agent_synthesis_prompt(
    candidate_profile: Dict[str, Any],
    evaluations: List[Dict[str, Any]],
    user_query: Optional[str] = None,
) -> str:
    """
    Build structured prompt combining candidate profile, user query, and opportunity evaluations.
    """
    profile_summary = {
        "name": candidate_profile.get("name"),
        "target_roles": candidate_profile.get("target_roles", []),
        "target_skills": candidate_profile.get("target_skills", []),
        "preferred_locations": candidate_profile.get("preferred_locations", []),
        "experience_levels": candidate_profile.get("experience_levels", []),
        "opportunity_types": candidate_profile.get("opportunity_types", []),
        "remote_preference": candidate_profile.get("remote_preference", "any"),
        "minimum_match_score": candidate_profile.get("minimum_match_score", 70.0),
    }

    prompt_sections = [
        "### CANDIDATE PROFILE & PREFERENCES:",
        json.dumps(profile_summary, indent=2),
    ]

    if user_query:
        prompt_sections.extend([
            "",
            "### CANDIDATE'S INQUIRY / INTENT:",
            f'"{user_query.strip()}"',
        ])

    prompt_sections.extend([
        "",
        "### EVALUATED OPPORTUNITIES (DETERMINISTIC STAGE-1 & SEMANTIC STAGE-2):",
        json.dumps(evaluations, indent=2),
        "",
        "### REQUIRED JSON SCHEMA:",
        """{
  "executive_summary": "High-level 2-3 sentence overview of candidate alignment with evaluated opportunities",
  "recommendations": [
    {
      "opportunity_id": "UUID of the opportunity",
      "title": "Opportunity title",
      "company": "Company name or null",
      "opportunity_type": "job/internship/hackathon",
      "location": "Location string or null",
      "remote": true/false,
      "stage1_score": 85.5,
      "stage2_relevance": 90,
      "recommendation": "strong_match / good_match / borderline / not_recommended",
      "confidence": 0.95,
      "key_strengths": ["Clear strength 1", "Clear strength 2"],
      "growth_areas": ["Skill or experience gap 1", "Gap 2"],
      "fit_reasoning": "2-3 sentences explaining why this opportunity is or is not an optimal match",
      "actionable_next_steps": ["Step 1 to tailor application", "Step 2 for interview prep"]
    }
  ],
  "skills_gap_analysis": [
    "Identified market skill gap across targets with recommendation"
  ],
  "strategic_advice": "Actionable career and application strategy tailored to candidate goals"
}""",
    ])

    return "\n".join(prompt_sections)

