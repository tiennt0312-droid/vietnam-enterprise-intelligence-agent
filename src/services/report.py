import json

from langchain_openai import ChatOpenAI

from src.core.config import get_settings
from src.schemas import CompanyOut, ReportOut


class ReportService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def generate(self, company) -> ReportOut:
        sources = [item.url for item in company.articles if item.url]
        if self.settings.has_openai:
            return self._generate_ai(company, sources)
        return self._generate_template(company, sources)

    def _generate_ai(self, company, sources: list[str]) -> ReportOut:
        payload = {
            "company": CompanyOut.model_validate(company).model_dump(mode="json"),
            "instruction": (
                "Use only supplied facts and state uncertainty. Return valid JSON with exactly these "
                "string keys: company_overview, business_description, industry_analysis, "
                "regulatory_risk, operational_risk, market_risk, news_summary, ai_credit_opinion. "
                "The AI credit opinion is research, not a credit rating."
            ),
        }
        llm = ChatOpenAI(api_key=self.settings.openai_api_key, model=self.settings.openai_model, temperature=0)
        response = llm.invoke(
            "You are a Vietnamese enterprise risk analyst. Produce concise, evidence-grounded analysis.\n"
            + json.dumps(payload, ensure_ascii=False)
        )
        text = response.content if isinstance(response.content, str) else str(response.content)
        text = text.removeprefix("```json").removesuffix("```").strip()
        data = json.loads(text)
        return ReportOut(company=CompanyOut.model_validate(company), sources=sources, generated_by=self.settings.openai_model, **data)

    def _generate_template(self, company, sources: list[str]) -> ReportOut:
        name = company.name
        news = company.articles
        facts = f"{name} is recorded with tax code {company.tax_code or 'not verified'} and address {company.address or 'not verified'}."
        caution = "Insufficient verified evidence for a definitive assessment; verify against official registries and audited financial statements."
        return ReportOut(
            company=CompanyOut.model_validate(company),
            company_overview=facts,
            business_description=company.industry or caution,
            industry_analysis=f"Industry classification: {company.industry or 'not verified'}. {caution}",
            regulatory_risk=caution,
            operational_risk=caution,
            market_risk=caution,
            news_summary=f"{len(news)} related public article(s) were collected. {caution}",
            ai_credit_opinion=f"Unrated / insufficient data. {caution}",
            sources=sources,
            generated_by="deterministic fallback (configure OPENAI_API_KEY for AI analysis)",
        )
