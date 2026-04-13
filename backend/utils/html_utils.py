import re
from difflib import SequenceMatcher
from typing import List

from bs4 import BeautifulSoup


SCRIPT_INJECTION_PATTERNS = [
    re.compile(r"<script[^>]*>.*?document\.cookie.*?</script>", re.IGNORECASE | re.DOTALL),
    re.compile(r"javascript:\s*alert\(", re.IGNORECASE),
]


def clean_html(html: str) -> str:
    cleaned = html
    for pattern in SCRIPT_INJECTION_PATTERNS:
        cleaned = pattern.sub("", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def extract_sections(soup: BeautifulSoup) -> List[dict]:
    sections = []
    selectors = ["section", "header", "main", "article", "footer", "nav", "div"]
    seen = set()

    for selector in selectors:
        for element in soup.find_all(selector):
            classes = " ".join(element.get("class", []))
            identity = f"{selector}:{classes[:80]}"
            if identity in seen:
                continue
            seen.add(identity)

            section_type = "generic"
            lower = classes.lower()
            if any(key in lower for key in ["hero", "banner"]):
                section_type = "hero"
            elif any(key in lower for key in ["feature", "benefit"]):
                section_type = "features"
            elif "price" in lower:
                section_type = "pricing"
            elif any(key in lower for key in ["testimonial", "review"]):
                section_type = "testimonials"
            elif selector == "footer":
                section_type = "footer"
            elif selector == "nav":
                section_type = "nav"

            snippet = str(element)[:2500]
            if len(snippet.strip()) < 50:
                continue

            sections.append(
                {
                    "section_type": section_type,
                    "html": snippet,
                    "classes": classes,
                }
            )

    return sections[:25]


def inject_personalization_style(html: str, colors: List[str]) -> str:
    if not colors:
        colors = ["#4f46e5", "#22d3ee"]

    style_block = (
        "<style id=\"troopod-personalization-style\">"
        ".troopod-highlight{"
        f"background: linear-gradient(90deg, {colors[0]}, {colors[min(1, len(colors)-1)]});"
        "-webkit-background-clip:text;background-clip:text;color:transparent;}"
        ".troopod-cta{box-shadow:0 6px 20px rgba(79,70,229,0.25);"
        "transition:transform .2s ease,box-shadow .2s ease;}"
        ".troopod-cta:hover{transform:translateY(-1px);box-shadow:0 10px 24px rgba(79,70,229,0.32);}"
        "</style>"
    )

    if "</head>" in html:
        return html.replace("</head>", f"{style_block}</head>", 1)
    return style_block + html


def html_diff_summary(original: str, personalized: str) -> List[str]:
    ratio = SequenceMatcher(None, original, personalized).ratio()
    summary = [f"Overall similarity ratio: {ratio:.2f}"]
    if len(personalized) > len(original):
        summary.append("Personalized HTML is longer, likely due to enriched copy.")
    elif len(personalized) < len(original):
        summary.append("Personalized HTML is shorter, likely due to tighter messaging.")
    else:
        summary.append("Personalized HTML length is unchanged.")
    return summary
