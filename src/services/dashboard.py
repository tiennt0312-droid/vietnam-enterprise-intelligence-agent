from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from src.db.models import Article, Company, DocumentChunk, PipelineRun
from src.schemas import DashboardStats


class DashboardService:
    def __init__(self, db: Session):
        self.db = db

    def stats(self) -> DashboardStats:
        latest = self.db.scalar(select(PipelineRun).order_by(desc(PipelineRun.started_at)).limit(1))
        return DashboardStats(
            companies=self.db.scalar(select(func.count()).select_from(Company)) or 0,
            articles=self.db.scalar(select(func.count()).select_from(Article)) or 0,
            embeddings=self.db.scalar(select(func.count()).select_from(DocumentChunk)) or 0,
            latest_pipeline_status=latest.status if latest else "never_run",
            latest_pipeline_at=latest.finished_at or latest.started_at if latest else None,
        )

