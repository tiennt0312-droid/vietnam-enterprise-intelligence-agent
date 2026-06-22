import logging
import re
from datetime import UTC, datetime

from sqlalchemy import delete
from sqlalchemy.orm import Session

from src.db.models import DocumentChunk, PipelineRun
from src.repositories.article import ArticleRepository
from src.repositories.company import CompanyRepository
from src.repositories.vector import VectorRepository
from src.services.embeddings import EmbeddingService
from src.services.web_search import PublicWebSearchService

logger = logging.getLogger(__name__)


def clean_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def chunk_text(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    if not text:
        return []
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start : start + size])
        start += max(1, size - overlap)
    return chunks


class EnterpriseETLPipeline:
    def __init__(self, db: Session):
        self.db = db
        self.company_repo = CompanyRepository(db)
        self.article_repo = ArticleRepository(db)
        self.vector_repo = VectorRepository(db)
        self.search = PublicWebSearchService()
        self.embedding = EmbeddingService()

    def run(self, queries: list[str]) -> PipelineRun:
        run = PipelineRun(pipeline_name="enterprise_etl", status="running")
        self.db.add(run)
        self.db.commit()
        processed = 0
        try:
            for query in queries:
                for company_data in self.search.search_company(query):
                    company = self.company_repo.upsert(company_data)
                    self._index_company(company)
                    for article_data in self.search.search_news(company.name):
                        article_data.update(company_id=company.id)
                        article = self.article_repo.upsert(article_data)
                        self._index_article(article)
                        processed += 1
                    processed += 1
                self.db.commit()
            run.status = "success"
            run.records_processed = processed
        except Exception as exc:
            self.db.rollback()
            run = self.db.merge(run)
            run.status = "failed"
            run.error_message = str(exc)[:2000]
            logger.exception("etl_failed")
        run.finished_at = datetime.now(UTC)
        self.db.commit()
        return run

    def _index_company(self, company) -> None:
        self.db.execute(delete(DocumentChunk).where(DocumentChunk.company_id == company.id, DocumentChunk.article_id.is_(None)))
        content = clean_text(
            f"Company: {company.name}. Tax code: {company.tax_code}. Address: {company.address}. "
            f"Legal representative: {company.legal_representative}. Industry: {company.industry}. Website: {company.website}."
        )
        self.vector_repo.add_chunk(
            company_id=company.id,
            content=content,
            chunk_index=0,
            metadata_={"title": company.name, "url": company.source_url, "type": "company"},
            embedding=self.embedding.embed(content),
        )

    def _index_article(self, article) -> None:
        self.db.execute(delete(DocumentChunk).where(DocumentChunk.article_id == article.id))
        text = clean_text(f"{article.title}. {article.summary}. {article.content}")
        for index, content in enumerate(chunk_text(text)):
            self.vector_repo.add_chunk(
                company_id=article.company_id,
                article_id=article.id,
                content=content,
                chunk_index=index,
                metadata_={"title": article.title, "url": article.url, "type": "news"},
                embedding=self.embedding.embed(content),
            )

