from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import Article


class ArticleRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert(self, data: dict) -> Article:
        article = self.db.scalar(select(Article).where(Article.url == data["url"]))
        if article is None:
            article = Article(**data)
            self.db.add(article)
        else:
            for key, value in data.items():
                if value is not None:
                    setattr(article, key, value)
        self.db.flush()
        return article

