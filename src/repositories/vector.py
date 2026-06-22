from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import DocumentChunk


class VectorRepository:
    def __init__(self, db: Session):
        self.db = db

    def add_chunk(self, **data) -> DocumentChunk:
        chunk = DocumentChunk(**data)
        self.db.add(chunk)
        self.db.flush()
        return chunk

    def similarity_search(
        self, embedding: list[float], company_id: UUID | None = None, limit: int = 6
    ) -> list[DocumentChunk]:
        statement = select(DocumentChunk).where(DocumentChunk.embedding.is_not(None))
        if company_id:
            statement = statement.where(DocumentChunk.company_id == company_id)
        statement = statement.order_by(DocumentChunk.embedding.cosine_distance(embedding)).limit(limit)
        return list(self.db.scalars(statement))

