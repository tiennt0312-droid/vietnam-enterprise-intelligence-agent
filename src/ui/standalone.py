import json
import uuid
from datetime import datetime
from typing import Any

from langchain_openai import ChatOpenAI

from src.core.config import get_settings
from src.services.web_search import PublicWebSearchService

DEMO_COMPANIES = [
    {
        "name": "CÔNG TY CỔ PHẦN SỮA VIỆT NAM",
        "tax_code": "0300588569",
        "address": "10 Tân Trào, Phường Tân Phú, Quận 7, Thành phố Hồ Chí Minh",
        "legal_representative": "Mai Kiều Liên",
        "industry": "Sản xuất và kinh doanh sản phẩm sữa",
        "website": "https://www.vinamilk.com.vn",
        "source_url": "https://www.vinamilk.com.vn",
    },
    {
        "name": "CÔNG TY CỔ PHẦN FPT",
        "tax_code": "0101248141",
        "address": "10 Phạm Văn Bạch, Cầu Giấy, Hà Nội",
        "legal_representative": "Trương Gia Bình",
        "industry": "Công nghệ thông tin và dịch vụ số",
        "website": "https://fpt.com",
        "source_url": "https://fpt.com",
    },
]


class StandaloneClient:
    """Single-process backend for Streamlit Community Cloud and local use."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.web = PublicWebSearchService()
        self.companies = [self._company(item) for item in DEMO_COMPANIES]

    @staticmethod
    def _company(item: dict[str, Any]) -> dict[str, Any]:
        payload = dict(item)
        payload["id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, payload.get("tax_code") or payload["name"]))
        payload["articles"] = payload.get("articles", [])
        return payload

    def search(self, query: str) -> dict[str, Any]:
        needle = query.casefold().strip()
        matches = [
            company
            for company in self.companies
            if needle in company["name"].casefold() or needle == company.get("tax_code")
        ]
        source = "built-in demo dataset"
        if not matches:
            try:
                matches = [self._company(item) for item in self.web.search_company(query)]
                source = "public web"
            except Exception:
                matches = []
                source = "public source temporarily unavailable"
        for company in matches:
            if not company["articles"]:
                company["articles"] = [
                    {**item, "published_at": item["published_at"].isoformat() if item.get("published_at") else None}
                    for item in self.web.search_news(company["name"], limit=8)
                ]
        return {"query": query, "source": source, "companies": matches}

    def report(self, company: dict[str, Any]) -> dict[str, Any]:
        if self.settings.has_openai:
            return self._ai_report(company)
        caution = "Chưa đủ dữ liệu đã kiểm chứng để kết luận; cần đối chiếu đăng ký doanh nghiệp và báo cáo tài chính chính thức."
        articles = company.get("articles", [])
        return {
            "company": company,
            "company_overview": f"{company['name']} có mã số thuế {company.get('tax_code') or 'chưa xác minh'}, địa chỉ {company.get('address') or 'chưa xác minh'}.",
            "business_description": company.get("industry") or caution,
            "industry_analysis": f"Ngành hoạt động: {company.get('industry') or 'chưa xác minh'}. {caution}",
            "regulatory_risk": caution,
            "operational_risk": caution,
            "market_risk": caution,
            "news_summary": f"Đã thu thập {len(articles)} bài viết công khai liên quan. {caution}",
            "ai_credit_opinion": f"Chưa xếp hạng / thiếu dữ liệu. {caution}",
            "sources": [item["url"] for item in articles if item.get("url")],
            "generated_by": "standalone fallback — thêm OPENAI_API_KEY để bật phân tích AI",
        }

    def _ai_report(self, company: dict[str, Any]) -> dict[str, Any]:
        fields = (
            "company_overview, business_description, industry_analysis, regulatory_risk, "
            "operational_risk, market_risk, news_summary, ai_credit_opinion"
        )
        prompt = (
            "Bạn là chuyên gia phân tích doanh nghiệp Việt Nam. Chỉ sử dụng dữ liệu được cung cấp, "
            "nêu rõ điều chưa chắc chắn. Trả về JSON hợp lệ với đúng các khóa: "
            f"{fields}. AI credit opinion không phải xếp hạng tín dụng chính thức.\n\n"
            f"Dữ liệu: {json.dumps(company, ensure_ascii=False, default=str)}"
        )
        response = ChatOpenAI(
            api_key=self.settings.openai_api_key,
            model=self.settings.openai_model,
            temperature=0,
        ).invoke(prompt)
        content = str(response.content).removeprefix("```json").removesuffix("```").strip()
        result = json.loads(content)
        result.update(
            company=company,
            sources=[item["url"] for item in company.get("articles", []) if item.get("url")],
            generated_by=self.settings.openai_model,
        )
        return result

    def chat(self, message: str, company: dict[str, Any] | None) -> dict[str, Any]:
        if not company:
            return {
                "answer": "Hãy tìm và chọn một doanh nghiệp trước để mình có phạm vi phân tích.",
                "citations": [],
                "generated_by": "standalone",
            }
        sources = company.get("articles", [])
        context = "\n".join(
            f"[{index}] {item.get('title')}: {item.get('summary') or ''}"
            for index, item in enumerate(sources, start=1)
        )
        if self.settings.has_openai:
            response = ChatOpenAI(
                api_key=self.settings.openai_api_key,
                model=self.settings.openai_model,
                temperature=0,
            ).invoke(
                "Trả lời bằng tiếng Việt như chuyên gia phân tích doanh nghiệp. Chỉ dùng hồ sơ và tin tức "
                "bên dưới; phân biệt sự kiện với suy luận và trích [số nguồn].\n\n"
                f"Hồ sơ: {json.dumps(company, ensure_ascii=False, default=str)}\n"
                f"Tin tức:\n{context}\n\nCâu hỏi: {message}"
            )
            answer = str(response.content)
        else:
            answer = (
                f"Hồ sơ hiện có của {company['name']}: ngành {company.get('industry') or 'chưa xác minh'}, "
                f"đại diện {company.get('legal_representative') or 'chưa xác minh'}. "
                f"Đã tìm thấy {len(sources)} nguồn tin. Thêm OPENAI_API_KEY để bật hỏi đáp phân tích sâu."
            )
        return {
            "answer": answer,
            "citations": [
                {"label": item.get("title", "Nguồn công khai"), "url": item.get("url")}
                for item in sources[:6]
            ],
            "generated_by": self.settings.openai_model if self.settings.has_openai else "standalone fallback",
        }

    def stats(self) -> dict[str, Any]:
        articles = sum(len(company.get("articles", [])) for company in self.companies)
        return {
            "companies": len(self.companies),
            "articles": articles,
            "embeddings": 0,
            "latest_pipeline_status": "standalone ready",
            "latest_pipeline_at": datetime.now().isoformat(),
        }
