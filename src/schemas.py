from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID | None = None
    title: str
    url: str
    source: str | None = None
    published_at: datetime | None = None
    summary: str | None = None
    sentiment: str | None = None


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID | None = None
    name: str
    tax_code: str | None = None
    address: str | None = None
    legal_representative: str | None = None
    industry: str | None = None
    website: str | None = None
    source_url: str | None = None
    articles: list[ArticleOut] = Field(default_factory=list)


class SearchResponse(BaseModel):
    query: str
    source: str
    companies: list[CompanyOut]


class ReportOut(BaseModel):
    company: CompanyOut
    company_overview: str
    business_description: str
    industry_analysis: str
    regulatory_risk: str
    operational_risk: str
    market_risk: str
    news_summary: str
    ai_credit_opinion: str
    sources: list[str] = Field(default_factory=list)
    generated_by: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=4000)
    company_id: UUID | None = None
    thread_id: str = "default"


class Citation(BaseModel):
    label: str
    url: str | None = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    generated_by: str


class DashboardStats(BaseModel):
    companies: int
    articles: int
    embeddings: int
    latest_pipeline_status: str
    latest_pipeline_at: datetime | None = None
