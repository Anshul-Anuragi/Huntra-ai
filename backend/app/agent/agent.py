import json
import logging
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID
import httpx

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agent.prompts import AGENT_SYSTEM_PROMPT, build_agent_synthesis_prompt
from app.agent.schemas import (
    AgentQueryRequest,
    AgentRecommendationResponse,
    OpportunityRecommendationItem,
)
from app.agent.tools.evaluation import evaluate_opportunity_semantic_fit
from app.agent.tools.matching import get_opportunity_matches
from app.agent.tools.opportunities import search_opportunities
from app.agent.tools.preferences import get_candidate_preferences
from app.ai.base import BaseAIProvider
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.mock_provider import MockAIProvider
from app.core.config import settings
from app.db.models.opportunity import Opportunity

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class OpportunityAgent:
    """
    Opportunity Intelligence Agent.
    Coordinates application tools to inspect candidate preferences, execute
    Stage-1 deterministic matching, trigger Stage-2 AI evaluation, and synthesize
    structured career intelligence and recommendations.
    """

    def __init__(self, ai_provider: Optional[BaseAIProvider] = None):
        self.ai_provider = ai_provider

    async def run(
        self,
        db: AsyncSession,
        request: AgentQueryRequest,
    ) -> AgentRecommendationResponse:
        # 1. TOOL 1: Retrieve candidate preferences
        candidate = await get_candidate_preferences(db, request.user_id)
        if not candidate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with id '{request.user_id}' not found.",
            )

        # Check query for explicit user intent (e.g. hackathon, competition, internship)
        query_text = (request.query or "").lower()
        explicit_type = None
        if "hackathon" in query_text:
            explicit_type = "hackathon"
        elif "competition" in query_text or "contest" in query_text:
            explicit_type = "competition"
        elif "internship" in query_text or "intern" in query_text:
            explicit_type = "internship"

        # 2. TOOL 2 & 3: Run deterministic Stage-1 matching
        matches = await get_opportunity_matches(
            db=db,
            user_id=request.user_id,
            opportunity_id=request.opportunity_id,
            limit=request.limit * 3,
        )

        # If user explicitly asked for a specific category (e.g. hackathon), search and evaluate that type
        if explicit_type and not request.opportunity_id:
            type_searched = await search_opportunities(
                db=db,
                opportunity_type=explicit_type,
                limit=request.limit,
            )
            existing_match_ids = {m.opportunity_id for m in matches}
            for s in type_searched:
                if s.id not in existing_match_ids:
                    s_matches = await get_opportunity_matches(
                        db=db,
                        user_id=request.user_id,
                        opportunity_id=s.id,
                        limit=1,
                    )
                    if s_matches:
                        matches.insert(0, s_matches[0])

        if not matches:
            return AgentRecommendationResponse(
                user_id=request.user_id,
                user_name=candidate.name,
                query=request.query,
                executive_summary=(
                    f"No active opportunities currently match the criteria for {candidate.name}. "
                    "Consider broadening target roles, location preferences, or minimum match score."
                ),
                total_evaluated=0,
                recommendations=[],
                skills_gap_analysis=[
                    "No active matches available for comprehensive skills gap analysis."
                ],
                strategic_advice=(
                    "Update your career preferences to include related roles and enable remote positions "
                    "to expand discovery reach."
                ),
                generated_at=_utcnow(),
                provider="mock" if settings.AI_PROVIDER == "mock" else "system",
            )

        # Fetch full opportunity details for evaluated matches including source relationship
        opp_ids = [m.opportunity_id for m in matches]
        opp_stmt = (
            select(Opportunity)
            .options(
                selectinload(Opportunity.skills),
                selectinload(Opportunity.source),
            )
            .where(Opportunity.id.in_(opp_ids))
        )
        opp_res = await db.execute(opp_stmt)
        opp_entities = {opp.id: opp for opp in opp_res.scalars().all()}

        # 3. TOOL 4: Execute Stage-2 Semantic AI Evaluation on top qualifying matches
        evaluations_for_synthesis: List[Dict[str, Any]] = []
        eval_results_by_id: Dict[UUID, Any] = {}

        candidate_pref_dict = candidate.model_dump()

        for match in matches[:request.limit]:
            opp = opp_entities.get(match.opportunity_id)
            if not opp:
                continue

            source_name = opp.source.name if opp.source else "Huntra AI"
            platform = None
            if opp.description and "[Source:" in opp.description and "Platform:" in opp.description:
                import re
                m_plat = re.search(r"Platform:\s*([^\]\n]+)", opp.description)
                if m_plat:
                    platform = m_plat.group(1).strip()
            elif opp.company and "via" in opp.company.lower():
                import re
                m_via = re.search(r"via\s+([^)]+)", opp.company, re.IGNORECASE)
                if m_via:
                    platform = m_via.group(1).strip()

            stage2_eval = None
            if request.include_stage2_ai and match.stage_2_eligible:
                stage2_eval = await evaluate_opportunity_semantic_fit(
                    opportunity=opp,
                    preferences=candidate_pref_dict,
                    ai_provider=self.ai_provider,
                )
                if stage2_eval:
                    eval_results_by_id[match.opportunity_id] = stage2_eval

            eval_dict = {
                "opportunity_id": str(opp.id),
                "title": opp.title,
                "company": opp.company,
                "opportunity_type": opp.opportunity_type,
                "location": opp.location,
                "remote": opp.remote,
                "source_name": source_name,
                "platform": platform,
                "stage1_rule_match": {
                    "total_score": match.total_score,
                    "skills_score": match.skills_score,
                    "matched_skills": match.matched_skills,
                    "missing_skills": match.missing_skills,
                    "role_score": match.role_score,
                    "location_score": match.location_score,
                    "experience_score": match.experience_score,
                    "type_score": match.type_score,
                    "recency_score": match.recency_score,
                    "stage_2_eligible": match.stage_2_eligible,
                },
                "stage2_ai_evaluation": stage2_eval.model_dump() if stage2_eval else None,
            }
            evaluations_for_synthesis.append(eval_dict)

        # 4. Synthesize Intelligence (Gemini or Fallback Deterministic Synthesizer)
        active_provider_name = (settings.AI_PROVIDER or "mock").lower()
        has_gemini_key = bool(settings.GEMINI_API_KEY)

        if (
            active_provider_name == "gemini"
            and has_gemini_key
            and not isinstance(self.ai_provider, MockAIProvider)
        ):
            try:
                synthesized = await self._synthesize_with_gemini(
                    candidate=candidate_pref_dict,
                    evaluations=evaluations_for_synthesis,
                    user_query=request.query,
                )
                return self._build_response_from_llm(
                    request=request,
                    candidate_name=candidate.name,
                    total_evaluated=len(matches),
                    llm_data=synthesized,
                    opp_entities=opp_entities,
                    provider_name="gemini",
                )
            except Exception as exc:
                logger.warning(
                    f"Gemini agent synthesis failed: {exc}. Falling back to deterministic intelligence synthesizer."
                )

        # Fallback / Mock synthesizer (resilient, deterministic, and offline-compatible)
        return self._synthesize_fallback(
            request=request,
            candidate=candidate_pref_dict,
            matches=matches[:request.limit],
            opp_entities=opp_entities,
            eval_results=eval_results_by_id,
            total_evaluated=len(matches),
            provider_name="mock" if active_provider_name == "mock" else "fallback",
        )

    async def _synthesize_with_gemini(
        self,
        candidate: Dict[str, Any],
        evaluations: List[Dict[str, Any]],
        user_query: Optional[str],
    ) -> Dict[str, Any]:
        """Invoke Gemini structured generation for rich synthesis."""
        url = (
            f"{GeminiProvider.BASE_URL}/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        prompt = build_agent_synthesis_prompt(
            candidate_profile=candidate,
            evaluations=evaluations,
            user_query=user_query,
        )

        payload = {
            "contents": [{"parts": [{"text": f"{AGENT_SYSTEM_PROMPT}\n\n{prompt}"}]}],
            "generationConfig": {
                "response_mime_type": "application/json",
                "temperature": 0.2,
            },
        }

        async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, json=payload, headers={"Content-Type": "application/json"})
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError("No candidates returned from Gemini.")

        raw_text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]

        return json.loads(raw_text.strip())

    def _build_response_from_llm(
        self,
        request: AgentQueryRequest,
        candidate_name: str,
        total_evaluated: int,
        llm_data: Dict[str, Any],
        opp_entities: Dict[UUID, Opportunity],
        provider_name: str,
    ) -> AgentRecommendationResponse:
        """Parse validated LLM JSON output into AgentRecommendationResponse."""
        raw_recs = llm_data.get("recommendations", [])
        recs: List[OpportunityRecommendationItem] = []

        for r in raw_recs:
            try:
                opp_id = UUID(str(r.get("opportunity_id")))
                source_name = r.get("source_name") or (opp.source.name if opp and opp.source else "Huntra AI")
                platform = r.get("platform")
                recs.append(
                    OpportunityRecommendationItem(
                        opportunity_id=opp_id,
                        title=r.get("title") or (opp.title if opp else "Opportunity"),
                        company=r.get("company") or (opp.company if opp else None),
                        opportunity_type=r.get("opportunity_type") or (opp.opportunity_type if opp else "job"),
                        location=r.get("location") or (opp.location if opp else None),
                        remote=bool(r.get("remote", opp.remote if opp else False)),
                        source_name=source_name,
                        platform=platform,
                        stage1_score=float(r.get("stage1_score", 75.0)),
                        stage2_relevance=int(r.get("stage2_relevance")) if r.get("stage2_relevance") is not None else None,
                        recommendation=str(r.get("recommendation", "good_match")),
                        confidence=float(r.get("confidence", 0.9)),
                        key_strengths=r.get("key_strengths", []),
                        growth_areas=r.get("growth_areas", []),
                        fit_reasoning=str(r.get("fit_reasoning", "Strong overall role and skill alignment.")),
                        actionable_next_steps=r.get("actionable_next_steps", []),
                        url=opp.url if opp else None,
                        application_deadline=opp.application_deadline if opp else None,
                    )
                )
            except Exception as e:
                logger.debug(f"Skipping malformed recommendation item from LLM: {e}")
                continue

        return AgentRecommendationResponse(
            user_id=request.user_id,
            user_name=candidate_name,
            query=request.query,
            executive_summary=llm_data.get(
                "executive_summary",
                f"Evaluated {total_evaluated} opportunities for {candidate_name} with tailored recommendations.",
            ),
            total_evaluated=total_evaluated,
            recommendations=recs,
            skills_gap_analysis=llm_data.get("skills_gap_analysis", []),
            strategic_advice=llm_data.get(
                "strategic_advice",
                "Focus on tailored applications emphasizing your strongest verified technical competencies.",
            ),
            generated_at=_utcnow(),
            provider=provider_name,
        )

    def _synthesize_fallback(
        self,
        request: AgentQueryRequest,
        candidate: Dict[str, Any],
        matches: List[Any],
        opp_entities: Dict[UUID, Opportunity],
        eval_results: Dict[UUID, Any],
        total_evaluated: int,
        provider_name: str,
    ) -> AgentRecommendationResponse:
        """Deterministic intelligence synthesizer for offline, mock, and fallback execution."""
        candidate_name = candidate.get("name", "Candidate")
        target_roles = candidate.get("target_roles", [])
        recommendations: List[OpportunityRecommendationItem] = []
        missing_skills_counter: Counter = Counter()

        for m in matches:
            opp = opp_entities.get(m.opportunity_id)
            if not opp:
                continue

            stage2_eval = eval_results.get(m.opportunity_id)
            s1_score = m.total_score

            source_name = opp.source.name if opp and opp.source else "Huntra AI"
            platform = None
            if opp.description and "[Source:" in opp.description and "Platform:" in opp.description:
                import re
                m_plat = re.search(r"Platform:\s*([^\]\n]+)", opp.description)
                if m_plat:
                    platform = m_plat.group(1).strip()
            elif opp.company and "via" in opp.company.lower():
                import re
                m_via = re.search(r"via\s+([^)]+)", opp.company, re.IGNORECASE)
                if m_via:
                    platform = m_via.group(1).strip()

            # Categorize recommendation
            if stage2_eval:
                rec_label = stage2_eval.recommendation.value
                relevance = stage2_eval.relevance_score
                confidence = stage2_eval.confidence
            else:
                if s1_score >= 85:
                    rec_label = "strong_match"
                elif s1_score >= 70:
                    rec_label = "good_match"
                elif s1_score >= 50:
                    rec_label = "borderline"
                else:
                    rec_label = "not_recommended"
                relevance = int(s1_score)
                confidence = 0.88

            # Strengths
            strengths: List[str] = []
            if m.matched_skills:
                strengths.append(f"Demonstrated skill overlap: {', '.join(m.matched_skills[:4])}")
            if m.role_score >= 25:
                strengths.append(f"Direct title alignment with target roles ({', '.join(target_roles[:2])})")
            if m.location_score >= 12:
                loc_status = "Remote eligible" if opp.remote else f"Matches target location ({opp.location})"
                strengths.append(loc_status)
            if not strengths:
                strengths.append("Foundational technical match for entry criteria")

            # Growth areas
            growth_areas: List[str] = []
            if m.missing_skills:
                missing_skills_counter.update(m.missing_skills)
                growth_areas.append(f"Missing target skills: {', '.join(m.missing_skills[:3])}")
            if stage2_eval and stage2_eval.concerns:
                growth_areas.extend(stage2_eval.concerns[:2])
            if not growth_areas:
                growth_areas.append("No critical qualification gaps identified")

            # Fit reasoning
            if stage2_eval and stage2_eval.key_reasons:
                fit_reasoning = " ".join(stage2_eval.key_reasons)
            else:
                fit_reasoning = (
                    f"Scored {s1_score:.1f}% Stage-1 match based on skill overlap ({m.skills_score:.0f} pts) "
                    f"and role alignment ({m.role_score:.0f} pts)."
                )

            # Next steps
            next_steps: List[str] = []
            if m.missing_skills:
                next_steps.append(f"Review core concepts in {m.missing_skills[0]} before interviewing")
            next_steps.append("Customize resume bullet points to emphasize verified matching skills")
            if opp.url:
                next_steps.append("Submit application directly via verified listing URL")

            recommendations.append(
                OpportunityRecommendationItem(
                    opportunity_id=opp.id,
                    title=opp.title,
                    company=opp.company,
                    opportunity_type=opp.opportunity_type,
                    location=opp.location,
                    remote=opp.remote,
                    source_name=source_name,
                    platform=platform,
                    stage1_score=s1_score,
                    stage2_relevance=relevance,
                    recommendation=rec_label,
                    confidence=confidence,
                    key_strengths=strengths,
                    growth_areas=growth_areas,
                    fit_reasoning=fit_reasoning,
                    actionable_next_steps=next_steps,
                    url=opp.url,
                    application_deadline=opp.application_deadline,
                )
            )

        # Aggregate skills gaps
        gap_analysis: List[str] = []
        for skill, count in missing_skills_counter.most_common(4):
            gap_analysis.append(f"Skill '{skill}' is requested in {count} evaluated opportunities.")
        if not gap_analysis:
            gap_analysis.append("Your current profile covers all explicitly stated target skills across matches.")

        query_lower = (request.query or "").lower()
        if "skill" in query_lower and ("miss" in query_lower or "gap" in query_lower):
            top_missing = [s for s, _ in missing_skills_counter.most_common(3)]
            if top_missing:
                summary = (
                    f"Based on your profile and evaluated opportunities across active sources, you are currently "
                    f"missing high-frequency skills: {', '.join(top_missing)}. Developing these will immediately "
                    f"boost your qualification rate."
                )
            else:
                summary = (
                    f"Great news for {candidate_name}: your profile covers all core skills identified in currently "
                    f"matched opportunities."
                )
        elif "hackathon" in query_lower and recommendations:
            summary = (
                f"Evaluated active opportunities for {candidate_name} and discovered {len(recommendations)} "
                f"top hackathon recommendations from sources like Hack Club tailored to your technical profile."
            )
        else:
            roles_str = ", ".join(target_roles[:2]) if target_roles else "target roles"
            summary = (
                f"Evaluated {total_evaluated} opportunities for {candidate_name}. Identified {len(recommendations)} "
                f"top candidate recommendations strongly aligned with {roles_str}."
            )

        advice = (
            "Prioritize applications where both role and skills overlap exceed 80%. Ensure your portfolio "
            "prominently displays projects demonstrating your top matched skills."
        )

        return AgentRecommendationResponse(
            user_id=request.user_id,
            user_name=candidate_name,
            query=request.query,
            executive_summary=summary,
            total_evaluated=total_evaluated,
            recommendations=recommendations,
            skills_gap_analysis=gap_analysis,
            strategic_advice=advice,
            generated_at=_utcnow(),
            provider=provider_name,
        )

