import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

import aiofiles
from cachetools import TTLCache
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import HttpUrl, TypeAdapter, ValidationError

from agents import AdAnalyzerAgent, CROPersonalizerAgent, OutputValidatorAgent, PageScraperAgent, ScrapingError
from config import get_settings
from models.schemas import PersonalizeResponse
from utils.html_utils import clean_html
from utils.image_utils import get_image_hash, validate_image

settings = get_settings()
Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("troopod.backend")

app = FastAPI(title="Troopod AI Landing Page Personalizer", version="1.0.0")

allow_origins = ["*"] if settings.ENVIRONMENT.lower() == "development" else settings.cors_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

cache = TTLCache(maxsize=256, ttl=settings.CACHE_TTL_SECONDS)
preview_store: TTLCache = TTLCache(maxsize=512, ttl=3600)

ad_analyzer = AdAnalyzerAgent()
page_scraper = PageScraperAgent()
cro_personalizer = CROPersonalizerAgent()
output_validator = OutputValidatorAgent()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    logger.info("%s %s", request.method, request.url.path)
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-MS"] = f"{elapsed_ms:.2f}"
    logger.info("Completed %s with status %s in %.2fms", request.url.path, response.status_code, elapsed_ms)
    return response


@app.exception_handler(404)
async def not_found_handler(_: Request, __):
    return JSONResponse(status_code=404, content={"success": False, "error": "The requested resource was not found."})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Validation failed.",
            "details": exc.errors(),
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(_: Request, exc: Exception):
    logger.exception("Unhandled server error")
    return JSONResponse(status_code=500, content={"success": False, "error": f"Internal server error: {exc}"})


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/save-preview")
async def save_preview(payload: dict):
    html = payload.get("html", "")
    if not html:
        raise HTTPException(status_code=400, detail="Missing HTML payload")

    session_id = str(uuid4())
    preview_store[session_id] = html

    file_path = Path(settings.UPLOAD_DIR) / f"preview-{session_id}.html"
    async with aiofiles.open(file_path, "w", encoding="utf-8") as file:
        await file.write(html)

    return {"session_id": session_id, "preview_url": f"/api/preview/{session_id}"}


@app.get("/api/preview/{session_id}", response_class=HTMLResponse)
async def get_preview(session_id: str):
    html = preview_store.get(session_id)
    if html:
        return HTMLResponse(content=html)

    file_path = Path(settings.UPLOAD_DIR) / f"preview-{session_id}.html"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Preview session not found")

    async with aiofiles.open(file_path, "r", encoding="utf-8") as file:
        return HTMLResponse(content=await file.read())


@app.post("/api/personalize", response_model=PersonalizeResponse)
async def personalize(
    landing_page_url: str = Form(...),
    ad_image: Optional[UploadFile] = File(None),
    ad_image_url: Optional[str] = Form(None),
):
    start_time = time.perf_counter()

    try:
        TypeAdapter(HttpUrl).validate_python(landing_page_url)
    except ValidationError:
        elapsed = time.perf_counter() - start_time
        return PersonalizeResponse(success=False, error="Invalid landing page URL", processing_time_seconds=elapsed)
    except Exception:
        elapsed = time.perf_counter() - start_time
        return PersonalizeResponse(success=False, error="Invalid landing page URL", processing_time_seconds=elapsed)

    if not ad_image and not ad_image_url:
        elapsed = time.perf_counter() - start_time
        return PersonalizeResponse(
            success=False,
            error="Provide either ad_image upload or ad_image_url",
            processing_time_seconds=elapsed,
        )

    image_bytes: bytes
    image_hash = ""

    try:
        if ad_image:
            is_valid, msg = await validate_image(ad_image, max_size_mb=settings.MAX_IMAGE_SIZE_MB)
            if not is_valid:
                elapsed = time.perf_counter() - start_time
                return PersonalizeResponse(success=False, error=msg, processing_time_seconds=elapsed)
            image_bytes = await ad_image.read()
            image_hash = get_image_hash(image_bytes)
        else:
            image_hash = get_image_hash((ad_image_url or "").encode("utf-8"))
            image_bytes = b""
    except Exception as exc:
        elapsed = time.perf_counter() - start_time
        return PersonalizeResponse(success=False, error=f"Image validation failed: {exc}", processing_time_seconds=elapsed)

    cache_key = f"{landing_page_url}:{image_hash}:{ad_image_url or ''}"
    if cache_key in cache:
        elapsed = time.perf_counter() - start_time
        cached = cache[cache_key]
        return PersonalizeResponse(success=True, data=cached, processing_time_seconds=elapsed)

    try:
        ad_input = image_bytes if ad_image else ad_image_url or ""
        ad_task = ad_analyzer.analyze(ad_input)
        scrape_task = page_scraper.scrape(landing_page_url)

        import asyncio

        ad_analysis, page_data = await asyncio.gather(ad_task, scrape_task)
    except ScrapingError as exc:
        elapsed = time.perf_counter() - start_time
        return PersonalizeResponse(
            success=False,
            error=f"Could not fetch the landing page: {exc}",
            processing_time_seconds=elapsed,
        )
    except Exception as exc:
        elapsed = time.perf_counter() - start_time
        return PersonalizeResponse(success=False, error=f"AI analysis failed: {exc}", processing_time_seconds=elapsed)

    try:
        personalization = await cro_personalizer.personalize(
            original_html=page_data["full_html"],
            page_data=page_data,
            ad_analysis=ad_analysis,
            original_url=landing_page_url,
        )
    except Exception as exc:
        elapsed = time.perf_counter() - start_time
        return PersonalizeResponse(success=False, error=f"Personalization failed: {exc}", processing_time_seconds=elapsed)

    try:
        validated_html, validator_warnings = output_validator.validate(
            original_html=page_data["full_html"],
            personalized_html=personalization.personalized_html,
            ad_analysis=ad_analysis,
        )
        personalization.personalized_html = clean_html(validated_html)
        personalization.warnings.extend(validator_warnings)
    except Exception as exc:
        personalization.warnings.append(f"Validation issue: {exc}")

    cache[cache_key] = personalization
    elapsed = time.perf_counter() - start_time

    return PersonalizeResponse(success=True, data=personalization, processing_time_seconds=elapsed)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")), reload=True)
