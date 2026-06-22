import re
import unicodedata
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from src.db.models import Company


def normalize_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


class CompanyRepository:
    def __init__(self, db: Session):
        self.db = db

    def search(self, query: str, limit: int = 10) -> list[Company]:
        normalized = normalize_name(query)
        statement = (
            select(Company)
            .options(selectinload(Company.articles))
            .where(
                or_(
                    Company.tax_code == re.sub(r"\D", "", query),
                    Company.normalized_name.contains(normalized),
                    Company.name.ilike(f"%{query}%"),
                )
            )
            .limit(limit)
        )
        return list(self.db.scalars(statement).unique())

    def get(self, company_id: UUID) -> Company | None:
        statement = (
            select(Company)
            .options(selectinload(Company.articles))
            .where(Company.id == company_id)
        )
        return self.db.scalar(statement)

    def upsert(self, data: dict) -> Company:
        tax_code = data.get("tax_code")
        company = self.db.scalar(select(Company).where(Company.tax_code == tax_code)) if tax_code else None
        if company is None:
            normalized = normalize_name(data["name"])
            company = self.db.scalar(select(Company).where(Company.normalized_name == normalized))
        if company is None:
            company = Company(name=data["name"], normalized_name=normalize_name(data["name"]))
            self.db.add(company)
        for key in ("name", "tax_code", "address", "legal_representative", "industry", "website", "source_url", "raw_data"):
            if data.get(key) is not None:
                setattr(company, key, data[key])
        company.normalized_name = normalize_name(company.name)
        self.db.flush()
        return company

