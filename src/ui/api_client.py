from typing import Any

import httpx

from src.core.config import get_settings
from src.ui.standalone import StandaloneClient


class APIClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.api_url.rstrip("/")
        self.standalone = StandaloneClient() if self.settings.standalone_mode else None

    def _request(self, method: str, path: str, **kwargs) -> Any:
        try:
            response = httpx.request(method, f"{self.base_url}{path}", timeout=60, **kwargs)
            response.raise_for_status()
            return response.json()
        except httpx.ConnectError as exc:
            raise RuntimeError("API is unavailable. Start the FastAPI service and PostgreSQL.") from exc
        except httpx.HTTPStatusError as exc:
            detail = exc.response.json().get("detail", exc.response.text)
            raise RuntimeError(str(detail)) from exc

    def search(self, query: str) -> dict:
        if self.standalone:
            return self.standalone.search(query)
        return self._request("GET", "/api/v1/companies/search", params={"q": query})

    def report(self, company_id: str, company: dict | None = None) -> dict:
        if self.standalone:
            if not company:
                raise RuntimeError("Company data is missing")
            return self.standalone.report(company)
        return self._request("POST", f"/api/v1/companies/{company_id}/report")

    def chat(self, message: str, company_id: str | None, company: dict | None = None) -> dict:
        if self.standalone:
            return self.standalone.chat(message, company)
        return self._request("POST", "/api/v1/agent/chat", json={"message": message, "company_id": company_id})

    def stats(self) -> dict:
        if self.standalone:
            return self.standalone.stats()
        return self._request("GET", "/api/v1/dashboard/stats")
