from datetime import UTC, datetime

from sqlalchemy.orm import Session

from src.db.models import PipelineRun
from src.repositories.article import ArticleRepository
from src.repositories.company import CompanyRepository


DEMO_COMPANIES = [
    {
        "name": "CÔNG TY CỔ PHẦN SỮA VIỆT NAM",
        "tax_code": "0300588569",
        "address": "10 Tân Trào, Phường Tân Phú, Quận 7, Thành phố Hồ Chí Minh",
        "legal_representative": "Mai Kiều Liên",
        "industry": "Sản xuất và kinh doanh sản phẩm sữa",
        "website": "https://www.vinamilk.com.vn",
        "source_url": "https://www.vinamilk.com.vn",
        "raw_data": {"demo": True, "notice": "Verify against official sources"},
    },
    {
        "name": "CÔNG TY CỔ PHẦN FPT",
        "tax_code": "0101248141",
        "address": "10 Phạm Văn Bạch, Cầu Giấy, Hà Nội",
        "legal_representative": "Trương Gia Bình",
        "industry": "Công nghệ thông tin và dịch vụ số",
        "website": "https://fpt.com",
        "source_url": "https://fpt.com",
        "raw_data": {"demo": True, "notice": "Verify against official sources"},
    },
]


def seed_demo(db: Session) -> int:
    companies = CompanyRepository(db)
    articles = ArticleRepository(db)
    count = 0
    for payload in DEMO_COMPANIES:
        company = companies.upsert(payload)
        articles.upsert(
            {
                "company_id": company.id,
                "title": f"Demo profile for {company.name}",
                "url": f"{company.website}/?source=enterprise-intelligence-demo",
                "source": "Company website",
                "summary": "Seed data for local portfolio demonstration. Refresh via ETL for current public news.",
                "published_at": None,
            }
        )
        count += 1
    db.add(PipelineRun(pipeline_name="demo_seed", status="success", records_processed=count, finished_at=datetime.now(UTC)))
    db.commit()
    return count

