import logging
import re
from datetime import datetime
from urllib.parse import quote_plus

import feedparser
import httpx
from bs4 import BeautifulSoup

from src.core.config import get_settings
from src.core.exceptions import ExternalSourceError

logger = logging.getLogger(__name__)


class PublicWebSearchService:
    """Best-effort public-source discovery; callers persist provenance URLs."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.headers = {"User-Agent": "VietnamEnterpriseIntelligence/1.0 (portfolio research)"}

    def search_company(self, query: str) -> list[dict]:
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(query + ' công ty mã số thuế')}"
        try:
            with httpx.Client(timeout=self.settings.request_timeout_seconds, follow_redirects=True) as client:
                response = client.get(url, headers=self.headers)
                response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            results = []
            for item in soup.select(".result")[:5]:
                anchor = item.select_one(".result__a")
                snippet = item.select_one(".result__snippet")
                if not anchor:
                    continue
                text = snippet.get_text(" ", strip=True) if snippet else ""
                tax_match = re.search(r"(?:mã số thuế|mst)\s*[:\-]?\s*(\d{10,14})", text, re.I)
                results.append(
                    {
                        "name": anchor.get_text(" ", strip=True),
                        "tax_code": tax_match.group(1) if tax_match else (query if query.isdigit() else None),
                        "source_url": anchor.get("href"),
                        "raw_data": {"search_snippet": text, "discovered_via": "DuckDuckGo"},
                    }
                )
            return results
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("company_search_failed", extra={"query": query, "error": str(exc)})
            raise ExternalSourceError("Public company search is temporarily unavailable") from exc

    def search_news(self, company_name: str, limit: int = 10) -> list[dict]:
        url = f"https://news.google.com/rss/search?q={quote_plus(company_name)}&hl=vi&gl=VN&ceid=VN:vi"
        try:
            feed = feedparser.parse(url)
            articles = []
            for entry in feed.entries[:limit]:
                published = None
                if getattr(entry, "published_parsed", None):
                    published = datetime(*entry.published_parsed[:6])
                articles.append(
                    {
                        "title": entry.title,
                        "url": entry.link,
                        "source": getattr(getattr(entry, "source", None), "title", "Google News"),
                        "published_at": published,
                        "summary": BeautifulSoup(getattr(entry, "summary", ""), "html.parser").get_text(" ", strip=True),
                    }
                )
            return articles
        except Exception as exc:
            logger.warning("news_search_failed", extra={"company": company_name, "error": str(exc)})
            return []

