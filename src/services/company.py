import logging
from uuid import UUID

from sqlalchemy.orm import Session

from src.core.exceptions import ExternalSourceError, NotFoundError
from src.repositories.article import ArticleRepository
from src.repositories.company import CompanyRepository
from src.services.web_search import PublicWebSearchService

logger = logging.getLogger(__name__)


class CompanyService:
    def __init__(self, db: Session):
        self.db = db
        self.companies = CompanyRepository(db)
        self.articles = ArticleRepository(db)
        self.web = PublicWebSearchService()

    def search(self, query: str, enrich: bool = True):
        local = self.companies.search(query)
        if local or not enrich:
            return "database", local
        try:
            discovered = self.web.search_company(query)
        except ExternalSourceError:
            return "unavailable", []
        companies = []
        for data in discovered:
            company = self.companies.upsert(data)
            for news in self.web.search_news(company.name, limit=6):
                news["company_id"] = company.id
                self.articles.upsert(news)
            companies.append(company)
        self.db.commit()
        return "public_web", self.companies.search(query)

    def get(self, company_id: UUID):
        company = self.companies.get(company_id)
        if not company:
            raise NotFoundError("Company not found")
        return company

