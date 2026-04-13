from typing import List, Optional

from pydantic import BaseModel, Field, HttpUrl


class AdAnalysisResult(BaseModel):
    headline: str
    subheadline: str
    primary_cta: str
    value_proposition: str
    tone: str
    target_audience: str
    key_benefits: List[str]
    color_palette: List[str]
    keywords: List[str]
    emotional_trigger: str
    brand_voice: str


class PageSection(BaseModel):
    section_type: str
    original_html: str
    suggested_changes: List[str]
    personalized_html: str
    cro_principles_applied: List[str]


class PersonalizationResult(BaseModel):
    original_url: str
    original_html: str
    ad_analysis: AdAnalysisResult
    personalized_html: str
    sections_modified: List[PageSection]
    changes_summary: List[str]
    cro_improvements: List[str]
    confidence_score: float = Field(ge=0.0, le=1.0)
    warnings: List[str]


class PersonalizeRequest(BaseModel):
    landing_page_url: HttpUrl
    ad_image_url: Optional[str] = None


class PersonalizeResponse(BaseModel):
    success: bool
    data: Optional[PersonalizationResult] = None
    error: Optional[str] = None
    processing_time_seconds: float
