import logging
import re
import asyncio
from typing import Any

import httpx
from bs4 import BeautifulSoup
from pydantic import HttpUrl, TypeAdapter, ValidationError

from config import get_settings
from utils.html_utils import extract_sections

logger = logging.getLogger(__name__)


class ScrapingError(Exception):
    pass


class PageScraperAgent:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def _fetch(self, url: str, verify: bool = True) -> httpx.Response:
        timeout = httpx.Timeout(self.settings.SCRAPE_TIMEOUT_SECONDS)
        limits = httpx.Limits(max_connections=5)
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/126.0.0.0 Safari/537.36"
            )
        }
        async with httpx.AsyncClient(
            timeout=timeout,
            headers=headers,
            follow_redirects=True,
            limits=limits,
            verify=verify,
        ) as client:
            return await client.get(url)

    async def scrape(self, url: str) -> dict[str, Any]:
        try:
            TypeAdapter(HttpUrl).validate_python(url)
        except ValidationError as exc:
            raise ScrapingError("Invalid landing page URL format") from exc
        except Exception as exc:
            raise ScrapingError("Invalid landing page URL") from exc

        response = None
        for attempt in range(2):
            try:
                response = await self._fetch(url)
                break
            except httpx.ConnectTimeout as exc:
                if attempt == 1:
                    raise ScrapingError("Page took too long to load") from exc
                await asyncio.sleep(2 ** (attempt + 1))
            except httpx.ConnectError as exc:
                if attempt == 1:
                    raise ScrapingError("Could not connect to the landing page") from exc
                await asyncio.sleep(2 ** (attempt + 1))
            except httpx.TransportError as exc:
                if "SSL" in str(exc).upper():
                    logger.warning("SSL error encountered, retrying with verify=False")
                    response = await self._fetch(url, verify=False)
                    break
                if attempt == 1:
                    raise ScrapingError("Network error while fetching landing page") from exc
                await asyncio.sleep(2 ** (attempt + 1))

        if response is None:
            raise ScrapingError("Failed to fetch landing page")

        if 400 <= response.status_code < 500:
            if response.status_code in {401, 403}:
                raise ScrapingError("Page not accessible (authorization/rate limiting). Try another URL.")
            raise ScrapingError(f"Page not accessible: {response.status_code}")
        if response.status_code >= 500:
            raise ScrapingError("Landing page server error")

        html = response.text
        soup = BeautifulSoup(html, "lxml")
        title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
        meta_desc = ""
        meta_node = soup.find("meta", attrs={"name": re.compile("description", re.I)})
        if meta_node:
            meta_desc = (meta_node.get("content") or "").strip()

        headlines = [tag.get_text(" ", strip=True) for tag in soup.find_all(["h1", "h2", "h3"]) if tag.get_text(strip=True)]
        cta_buttons = [
            tag.get_text(" ", strip=True)
            for tag in soup.find_all(["a", "button"])
            if tag.get_text(strip=True)
        ]
        images = [
            {"src": img.get("src", ""), "alt": img.get("alt", "")}
            for img in soup.find_all("img")
        ]

        color_mentions = []
        for element in soup.find_all(style=True):
            style = element.get("style", "")
            if "color" in style.lower() or "background" in style.lower():
                color_mentions.append(style)
        for style_tag in soup.find_all("style"):
            css = style_tag.get_text(" ", strip=True)
            if "--" in css or "color" in css.lower():
                color_mentions.append(css[:300])

        body_text = soup.get_text(" ", strip=True)
        word_count = len(body_text.split())

        sections = extract_sections(soup)
        hero_section = next((sec["html"] for sec in sections if sec["section_type"] == "hero"), sections[0]["html"] if sections else "")

        return {
            "full_html": html,
            "title": title,
            "meta_description": meta_desc,
            "hero_section": hero_section,
            "headlines": headlines[:50],
            "cta_buttons": cta_buttons[:50],
            "images": images,
            "color_mentions": color_mentions[:30],
            "word_count": word_count,
            "sections": sections,
            "js_heavy_note": "Dynamic JS-rendered content may be missing from static scrape.",
        }
