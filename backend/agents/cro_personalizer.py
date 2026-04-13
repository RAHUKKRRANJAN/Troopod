import json
import logging
import re
from typing import Any, List

from openai import AsyncOpenAI
from bs4 import BeautifulSoup

from config import get_settings
from models.schemas import AdAnalysisResult, PageSection, PersonalizationResult
from utils.html_utils import html_diff_summary, inject_personalization_style
from utils.retry_utils import openai_retry

logger = logging.getLogger(__name__)


class CROPersonalizerAgent:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = (
            AsyncOpenAI(api_key=self.settings.llm_api_key, base_url=self.settings.OPENAI_BASE_URL)
            if self.settings.llm_api_key
            else None
        )

    def _chunk_html(self, html: str, max_chars: int = 8000) -> List[str]:
        return [html[i:i + max_chars] for i in range(0, len(html), max_chars)]

    @openai_retry
    async def _call_openai(self, prompt: str) -> str:
        if self.client is None:
            raise RuntimeError("Missing API key. Set OPENAI_API_KEY or GROQ_API_KEY in backend/.env")
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an elite CRO (Conversion Rate Optimization) specialist and personalization engineer with 20 years of experience working with Fortune 500 companies. "
                    "You specialize in matching landing page content to ad creative messaging to improve message match, reduce bounce rate, and increase conversions. "
                    "Your task: Enhance an existing landing page HTML to match an ad creative's messaging, tone, and visual identity. Follow these rules STRICTLY: "
                    "1. NEVER completely replace the page - only ENHANCE existing content "
                    "2. PRESERVE all existing HTML structure, CSS classes, and JavaScript "
                    "3. PRESERVE all navigation, footer, legal text exactly as-is "
                    "4. ONLY modify: headlines, subheadlines, hero text, CTA button text, benefit descriptions, value proposition text "
                    "5. ADD: personalization elements that match ad messaging "
                    "6. Apply CRO principles: message match, urgency, social proof highlighting, benefit-focused copy, clear CTAs "
                    "7. Return COMPLETE valid HTML only - no markdown, no explanation "
                    "8. All modifications must be subtle, professional, and believable "
                    "9. Do not hallucinate fake statistics, awards, or contact details. "
                    "10. DO NOT modify <style> tags. "
                    "11. DO NOT modify <link> tags. "
                    "12. DO NOT modify layout containers (div structure)."
                ),
            },
            {"role": "user", "content": prompt},
        ]

        try:
            response = await self.client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                temperature=0.3,
                max_tokens=3500,
                response_format={"type": "json_object"},
                messages=messages,
            )
        except Exception as exc:
            if "response_format" in str(exc).lower() or "json_object" in str(exc).lower():
                response = await self.client.chat.completions.create(
                    model=self.settings.OPENAI_MODEL,
                    temperature=0.3,
                    max_tokens=3500,
                    messages=messages,
                )
            else:
                raise
        return response.choices[0].message.content or "{}"

    def _extract_payload(self, raw: str) -> dict[str, Any]:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{[\s\S]*\}", raw)
            if match:
                return json.loads(match.group(0))
        return {}

    def _local_personalize(
        self,
        original_html: str,
        page_data: dict,
        ad_analysis: AdAnalysisResult,
        original_url: str,
    ) -> PersonalizationResult:
        soup = BeautifulSoup(original_html, "lxml")

        if soup.title and ad_analysis.headline:
            soup.title.string = f"{ad_analysis.headline} | {soup.title.get_text(strip=True)}"

        headline_nodes = soup.find_all(["h1", "h2"], limit=3)
        if headline_nodes:
            headline_nodes[0].string = ad_analysis.headline
            if len(headline_nodes) > 1:
                headline_nodes[1].string = ad_analysis.subheadline

        paragraph = soup.find("p")
        if paragraph and ad_analysis.value_proposition:
            paragraph.string = ad_analysis.value_proposition

        for cta in soup.find_all(["a", "button"], limit=5):
            txt = cta.get_text(" ", strip=True)
            if txt:
                cta.string = ad_analysis.primary_cta

        personalized_html = inject_personalization_style(str(soup), ad_analysis.color_palette)

        return PersonalizationResult(
            original_url=original_url,
            original_html=original_html,
            ad_analysis=ad_analysis,
            personalized_html=personalized_html,
            sections_modified=[
                PageSection(
                    section_type="hero",
                    original_html=page_data.get("hero_section", "")[:3000],
                    personalized_html=personalized_html[:3000],
                    suggested_changes=[
                        "Updated headline/subheadline for message match",
                        "Aligned primary CTA text with ad intent",
                        "Refreshed value proposition wording in lead content",
                    ],
                    cro_principles_applied=["Message Match", "Benefit-First Copy", "Single Primary CTA"],
                )
            ],
            changes_summary=[
                "Headline and subheadline tuned to ad messaging.",
                "Primary CTA labels aligned with campaign intent.",
                "Lead value proposition wording updated for conversion clarity.",
            ],
            cro_improvements=[
                "Message Match",
                "Benefit-First Copy",
                "Single Primary CTA",
                "Emotional Continuity",
            ],
            confidence_score=0.67,
            warnings=["Used deterministic personalization fallback for provider compatibility."],
        )

    async def personalize(
        self,
        original_html: str,
        page_data: dict,
        ad_analysis: AdAnalysisResult,
        original_url: str,
    ) -> PersonalizationResult:
        if self.settings.using_groq:
            return self._local_personalize(original_html, page_data, ad_analysis, original_url)

        warnings: List[str] = []
        chunks = self._chunk_html(original_html)
        html_input = chunks[0]
        if len(chunks) > 1:
            warnings.append("Large HTML detected; personalization used the first chunk to stay within model limits.")

        prompt = (
            "AD CREATIVE ANALYSIS:\n"
            f"{ad_analysis.model_dump_json(indent=2)}\n\n"
            "ORIGINAL PAGE DATA:\n"
            f"- Title: {page_data.get('title', '')}\n"
            f"- Current Headlines: {page_data.get('headlines', [])}\n"
            f"- Current CTAs: {page_data.get('cta_buttons', [])}\n\n"
            "ORIGINAL HTML:\n"
            f"{html_input}\n\n"
            "TASK:\n"
            "1. Modify this HTML to create a personalized version that:\n"
            f"a) Matches the ad's headline/messaging: '{ad_analysis.headline}'\n"
            f"b) Reflects the ad's tone: '{ad_analysis.tone}'\n"
            f"c) Uses the ad's value proposition: '{ad_analysis.value_proposition}'\n"
            f"d) Targets the audience: '{ad_analysis.target_audience}'\n"
            "e) Applies CRO principles: message match, benefit-first copy, single primary CTA, urgency where relevant, social proof, trust signals, visual hierarchy, emotional continuity\n\n"
            "2. Return a JSON object with:\n"
            "{\n"
            "  \"personalized_html\": \"<complete modified HTML string>\",\n"
            "  \"changes_summary\": [\"list of what was changed and why\"],\n"
            "  \"cro_improvements\": [\"list of CRO principles applied\"],\n"
            "  \"sections_modified\": [\n"
            "    {\n"
            "      \"section_type\": \"hero\",\n"
            "      \"original_html\": \"...\",\n"
            "      \"personalized_html\": \"...\",\n"
            "      \"suggested_changes\": [\"...\"],\n"
            "      \"cro_principles_applied\": [\"...\"]\n"
            "    }\n"
            "  ],\n"
            "  \"confidence_score\": 0.0,\n"
            "  \"warnings\": [\"any quality concerns or limitations\"]\n"
            "}\n"
            "IMPORTANT: Return ONLY valid JSON. No markdown code blocks."
        )

        try:
            raw = await self._call_openai(prompt)
            payload = self._extract_payload(raw)
            personalized_html = payload.get("personalized_html", "")
            if not personalized_html:
                html_match = re.search(r"<[\s\S]*>", raw)
                if html_match:
                    personalized_html = html_match.group(0)
                    warnings.append("JSON parsing failed partially; extracted HTML from raw output.")

            if len(personalized_html) < 100:
                raise ValueError("Personalized HTML too short")
            if "</html>" not in personalized_html.lower() and "</body>" not in personalized_html.lower():
                raise ValueError("Personalized HTML appears incomplete")

            ratio = len(personalized_html) / max(len(original_html), 1)
            if ratio < 0.9 or ratio > 1.3:
                warnings.append("Personalized structure ratio is outside preferred 90%-130% range.")

            personalized_html = inject_personalization_style(personalized_html, ad_analysis.color_palette)

            sections_raw = payload.get("sections_modified", [])
            sections_modified: List[PageSection] = []
            for section in sections_raw:
                try:
                    sections_modified.append(PageSection.model_validate(section))
                except Exception:
                    continue

            if not sections_modified:
                sections_modified = [
                    PageSection(
                        section_type="hero",
                        original_html=page_data.get("hero_section", "")[:3000],
                        personalized_html=personalized_html[:3000],
                        suggested_changes=["Aligned hero messaging and CTA with ad creative insights."],
                        cro_principles_applied=["Message Match", "Benefit-First Copy", "Single Primary CTA"],
                    )
                ]

            changes_summary = payload.get("changes_summary") or html_diff_summary(original_html, personalized_html)
            cro_improvements = payload.get("cro_improvements") or [
                "Improved message match between ad and hero section",
                "Clarified value proposition and CTA",
                "Reinforced benefit-first framing",
            ]

            warnings.extend(payload.get("warnings", []))
            confidence = float(payload.get("confidence_score", 0.72))
            confidence = min(max(confidence, 0.0), 1.0)

            return PersonalizationResult(
                original_url=original_url,
                original_html=original_html,
                ad_analysis=ad_analysis,
                personalized_html=personalized_html,
                sections_modified=sections_modified,
                changes_summary=changes_summary,
                cro_improvements=cro_improvements,
                confidence_score=confidence,
                warnings=warnings,
            )
        except Exception as exc:
            logger.exception("Personalization failed")
            return PersonalizationResult(
                original_url=original_url,
                original_html=original_html,
                ad_analysis=ad_analysis,
                personalized_html=original_html,
                sections_modified=[],
                changes_summary=["Fell back to original HTML due to personalization error."],
                cro_improvements=[],
                confidence_score=0.3,
                warnings=warnings + [f"Personalization failed: {exc}"],
            )
