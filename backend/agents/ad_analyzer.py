import io
import json
import logging
import re
from typing import Any

from openai import AsyncOpenAI
from PIL import Image, UnidentifiedImageError

from config import get_settings
from models.schemas import AdAnalysisResult
from utils.image_utils import fetch_image_from_url, to_base64
from utils.retry_utils import openai_retry

logger = logging.getLogger(__name__)


class AdAnalyzerAgent:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = (
            AsyncOpenAI(api_key=self.settings.llm_api_key, base_url=self.settings.OPENAI_BASE_URL)
            if self.settings.llm_api_key
            else None
        )

    async def _prepare_image(self, image_source: str | bytes) -> tuple[str, bytes]:
        if isinstance(image_source, bytes):
            image_bytes = image_source
        else:
            image_bytes = await fetch_image_from_url(image_source, timeout=self.settings.SCRAPE_TIMEOUT_SECONDS)

        if len(image_bytes) > self.settings.MAX_IMAGE_SIZE_MB * 1024 * 1024:
            raise ValueError(f"Image exceeds {self.settings.MAX_IMAGE_SIZE_MB}MB size limit")

        try:
            img = Image.open(io.BytesIO(image_bytes))
            image_format = (img.format or "").upper()
        except (UnidentifiedImageError, OSError) as exc:
            raise ValueError("Corrupt or unsupported image") from exc

        format_map = {
            "JPEG": "image/jpeg",
            "JPG": "image/jpeg",
            "PNG": "image/png",
            "WEBP": "image/webp",
            "GIF": "image/gif",
        }
        if image_format not in format_map:
            raise ValueError("Unsupported image format. Use JPEG/PNG/WEBP/GIF")

        return to_base64(image_bytes, format_map[image_format]), image_bytes

    def _fallback_extract(self, raw: str) -> dict[str, Any]:
        match = re.search(r"\{[\s\S]*\}", raw)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        raise ValueError("Unable to parse ad analysis response")

    def _dominant_hex_colors(self, image_bytes: bytes, max_colors: int = 5) -> list[str]:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image = image.convert("RGB").resize((128, 128))
            quantized = image.quantize(colors=max_colors, method=Image.FASTOCTREE)
            palette = quantized.getpalette() or []
            color_counts = quantized.getcolors() or []
            sorted_idx = sorted(color_counts, key=lambda item: item[0], reverse=True)

            hex_colors: list[str] = []
            for _, color_index in sorted_idx:
                base = color_index * 3
                if base + 2 >= len(palette):
                    continue
                r, g, b = palette[base], palette[base + 1], palette[base + 2]
                hex_color = f"#{r:02x}{g:02x}{b:02x}"
                if hex_color not in hex_colors:
                    hex_colors.append(hex_color)
                if len(hex_colors) >= max_colors:
                    break

            return hex_colors or ["#1f2937", "#111827", "#3b82f6"]

    def _local_fallback_analysis(self, image_bytes: bytes) -> AdAnalysisResult:
        palette = self._dominant_hex_colors(image_bytes)
        return AdAnalysisResult(
            headline="Special Limited-Time Offer",
            subheadline="Personalized from visual cues when AI vision provider is unavailable.",
            primary_cta="Shop Now",
            value_proposition="Highlighting immediate value and stronger message match.",
            tone="bold",
            target_audience="Value-conscious online shoppers",
            key_benefits=[
                "Clear offer-led messaging",
                "Stronger CTA emphasis",
                "Improved visual-message continuity",
            ],
            color_palette=palette,
            keywords=["sale", "offer", "discount", "limited", "shop", "save"],
            emotional_trigger="FOMO",
            brand_voice="Confident, conversion-focused, and direct",
        )

    @openai_retry
    async def _call_openai(self, data_url: str) -> str:
        if self.client is None:
            raise RuntimeError("Missing API key. Set OPENAI_API_KEY or GROQ_API_KEY in backend/.env")
        schema = {
            "headline": "string",
            "subheadline": "string",
            "primary_cta": "string",
            "value_proposition": "string",
            "tone": "urgent|friendly|professional|playful|inspirational|authoritative|empathetic|bold",
            "target_audience": "string",
            "key_benefits": ["string"],
            "color_palette": ["#000000"],
            "keywords": ["string"],
            "emotional_trigger": "string",
            "brand_voice": "string",
        }

        messages = [
            {
                "role": "system",
                "content": "You are an expert digital marketing analyst and CRO specialist with 15 years of experience analyzing ad creatives. Analyze the given ad creative image with extreme precision. You MUST return valid JSON only, no markdown, no explanation outside the JSON.",
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Analyze this ad creative and extract the following in JSON format matching this exact schema: "
                            f"{json.dumps(schema)}. Rules: "
                            "- headline: The main text/headline visible in the ad "
                            "- subheadline: Secondary text if present, else infer from context "
                            "- primary_cta: The call-to-action button text or implied action "
                            "- value_proposition: Core value being offered "
                            "- tone: One of [urgent, friendly, professional, playful, inspirational, authoritative, empathetic, bold] "
                            "- target_audience: Infer from visuals, text, style "
                            "- key_benefits: List of 3-5 benefits shown/implied "
                            "- color_palette: Extract 3-5 dominant hex colors from the image "
                            "- keywords: 5-10 important keywords from the ad "
                            "- emotional_trigger: Primary emotion being triggered (FOMO, trust, excitement, etc.) "
                            "- brand_voice: Description of the brand personality "
                            "If any field cannot be determined, provide a reasonable inference based on visual context. Never leave any field empty."
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            },
        ]

        try:
            response = await self.client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                temperature=0.3,
                max_tokens=900,
                response_format={"type": "json_object"},
                messages=messages,
            )
        except Exception as exc:
            # Some OpenAI-compatible providers may not support response_format.
            if "response_format" in str(exc).lower() or "json_object" in str(exc).lower():
                response = await self.client.chat.completions.create(
                    model=self.settings.OPENAI_MODEL,
                    temperature=0.3,
                    max_tokens=900,
                    messages=messages,
                )
            else:
                raise
        return response.choices[0].message.content or "{}"

    async def analyze(self, image_source: str | bytes) -> AdAnalysisResult:
        try:
            if self.settings.using_groq:
                if isinstance(image_source, bytes):
                    return self._local_fallback_analysis(image_source)
                _, image_bytes = await self._prepare_image(image_source)
                return self._local_fallback_analysis(image_bytes)

            data_url, image_bytes = await self._prepare_image(image_source)
            raw = await self._call_openai(data_url)
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                payload = self._fallback_extract(raw)
            return AdAnalysisResult.model_validate(payload)
        except Exception as exc:
            logger.warning("Ad analysis via LLM failed, using local fallback: %s", exc)
            try:
                if isinstance(image_source, bytes):
                    return self._local_fallback_analysis(image_source)
                _, image_bytes = await self._prepare_image(image_source)
                return self._local_fallback_analysis(image_bytes)
            except Exception:
                logger.exception("Ad analysis failed")
                raise RuntimeError(f"Ad analysis failed: {exc}") from exc
