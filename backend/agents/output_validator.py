import re
from typing import List, Tuple

from bs4 import BeautifulSoup

from models.schemas import AdAnalysisResult


class OutputValidatorAgent:
    ACTION_WORDS = ["get", "start", "try", "buy", "sign", "join", "learn", "download", "book", "schedule"]

    def validate(
        self,
        original_html: str,
        personalized_html: str,
        ad_analysis: AdAnalysisResult,
    ) -> Tuple[str, List[str]]:
        warnings: List[str] = []

        # Ensure critical layout styles preserved.
        if "<style" in original_html.lower() and "<style" not in personalized_html.lower():
            personalized_html = original_html
            warnings.append("Reverted due to missing styles")

        original_soup = BeautifulSoup(original_html, "lxml")
        personalized_soup = BeautifulSoup(personalized_html, "lxml")

        self._ensure_structure(original_soup, personalized_soup, warnings)
        self._detect_hallucinations(original_soup, personalized_soup, warnings)
        self._preserve_links(original_soup, personalized_soup, warnings)
        self._preserve_scripts(original_soup, personalized_soup, warnings)
        self._preserve_link_tags(original_soup, personalized_soup, warnings)
        self._content_reasonableness(original_html, str(personalized_soup), warnings)
        self._validate_cta(personalized_soup, warnings)
        personalized_soup = self._ensure_parseable(personalized_soup, warnings)

        cleaned = personalized_soup.prettify()
        return cleaned, warnings

    def _ensure_structure(self, original: BeautifulSoup, personalized: BeautifulSoup, warnings: List[str]) -> None:
        body = personalized.find("body")
        if not personalized.find("head") and original.find("head"):
            html_tag = personalized.find("html") or personalized
            html_tag.insert(0, original.find("head"))
            warnings.append("Missing <head> restored from original.")

        if not body and original.find("body"):
            html_tag = personalized.find("html") or personalized
            html_tag.append(original.find("body"))
            warnings.append("Missing <body> restored from original.")
            body = personalized.find("body")

        if body and not personalized.find("nav") and original.find("nav"):
            body.insert(0, original.find("nav"))
            warnings.append("Missing navigation restored from original.")

        if body and not personalized.find("footer") and original.find("footer"):
            body.append(original.find("footer"))
            warnings.append("Missing footer restored from original.")

    def _detect_hallucinations(self, original: BeautifulSoup, personalized: BeautifulSoup, warnings: List[str]) -> None:
        text = personalized.get_text(" ", strip=True)
        placeholders = [r"\[COMPANY NAME\]", r"\[INSERT HERE\]", r"lorem ipsum", r"555[-\s]?\d{3,4}"]
        if any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in placeholders):
            warnings.append("Hallucinated placeholder text detected; attempted cleanup.")
            for node in personalized.find_all(string=re.compile(r"lorem ipsum|\[COMPANY NAME\]|\[INSERT HERE\]", re.I)):
                node.replace_with("")

        original_stats = set(re.findall(r"\b\d+[\d,]*(?:\.\d+)?\b", original.get_text(" ", strip=True)))
        for stat in re.findall(r"\b\d+[\d,]*(?:\.\d+)?\b", text):
            if stat not in original_stats and int(stat.replace(",", "")) > 1000000:
                warnings.append("Potentially fabricated large statistic detected.")
                break

        original_imgs = {img.get("src") for img in original.find_all("img") if img.get("src")}
        for img in personalized.find_all("img"):
            src = img.get("src")
            if src and src not in original_imgs and not src.startswith(("data:", "http://", "https://")):
                warnings.append("New potentially broken image reference detected; reverted image source.")
                replacement = original.find("img")
                if replacement and replacement.get("src"):
                    img["src"] = replacement["src"]

    def _preserve_links(self, original: BeautifulSoup, personalized: BeautifulSoup, warnings: List[str]) -> None:
        original_links = {a.get("href") for a in original.find_all("a") if a.get("href")}
        personalized_links = {a.get("href") for a in personalized.find_all("a") if a.get("href")}
        missing = [link for link in original_links if link not in personalized_links]

        if missing:
            warnings.append("Some original links were missing and have been restored.")
            body = personalized.find("body") or personalized
            for href in missing:
                anchor = original.find("a", href=href)
                if anchor:
                    body.append(anchor)

    def _preserve_scripts(self, original: BeautifulSoup, personalized: BeautifulSoup, warnings: List[str]) -> None:
        original_scripts = [str(script) for script in original.find_all("script")]
        personalized_scripts = {str(script) for script in personalized.find_all("script")}
        missing = [script for script in original_scripts if script not in personalized_scripts]
        if missing:
            warnings.append("Missing scripts were restored from original page.")
            body = personalized.find("body") or personalized
            for script in missing:
                body.append(BeautifulSoup(script, "lxml"))

    def _preserve_link_tags(self, original: BeautifulSoup, personalized: BeautifulSoup, warnings: List[str]) -> None:
        original_links = [str(tag) for tag in original.find_all("link")]
        personalized_links = {str(tag) for tag in personalized.find_all("link")}
        missing = [tag for tag in original_links if tag not in personalized_links]
        if missing:
            warnings.append("Missing stylesheet/resource <link> tags were restored.")
            head = personalized.find("head") or personalized
            for link_tag in missing:
                head.append(BeautifulSoup(link_tag, "lxml"))

    def _ensure_parseable(self, personalized: BeautifulSoup, warnings: List[str]) -> BeautifulSoup:
        try:
            reparsed = BeautifulSoup(str(personalized), "html5lib")
            return BeautifulSoup(str(reparsed), "lxml")
        except Exception:
            warnings.append("HTML parseability check failed; returned best-effort output.")
            return personalized

    def _content_reasonableness(self, original_html: str, personalized_html: str, warnings: List[str]) -> None:
        if not original_html:
            return
        ratio = len(personalized_html) / max(len(original_html), 1)
        if ratio < 0.85:
            warnings.append("Significant content may have been removed.")
        if ratio > 1.4:
            warnings.append("Significant content may have been added.")

    def _validate_cta(self, personalized: BeautifulSoup, warnings: List[str]) -> None:
        ctas = [
            el.get_text(" ", strip=True).lower()
            for el in personalized.find_all(["a", "button"])
            if el.get_text(strip=True)
        ]
        if not ctas:
            warnings.append("No CTA button found in personalized version.")
            return
        if not any(any(word in cta for word in self.ACTION_WORDS) for cta in ctas):
            warnings.append("CTA text may not be action-oriented.")
