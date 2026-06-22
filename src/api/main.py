import logging
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import Depends, FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.core.exceptions import AppError, NotFoundError
from src.core.logging import configure_logging
from src.db.session import get_db
from src.schemas import ChatRequest, ChatResponse, CompanyOut, DashboardStats, ReportOut, SearchResponse
from src.services.agent import EnterpriseAgent
from src.services.company import CompanyService
from src.services.dashboard import DashboardService
from src.services.report import ReportService

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("api_started", extra={"environment": settings.app_env})
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    status = 404 if isinstance(exc, NotFoundError) else 422
    return JSONResponse(status_code=status, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def unexpected_error_handler(_: Request, exc: Exception):
    logger.exception("unhandled_error", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Unexpected server error"})


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "healthy", "service": "api"}


@app.get("/api/v1/companies/search", response_model=SearchResponse)
def search_companies(
    q: str = Query(min_length=2, max_length=200), enrich: bool = True, db: Session = Depends(get_db)
):
    source, companies = CompanyService(db).search(q.strip(), enrich)
    return SearchResponse(query=q, source=source, companies=[CompanyOut.model_validate(item) for item in companies])


@app.get("/api/v1/companies/{company_id}", response_model=CompanyOut)
def get_company(company_id: UUID, db: Session = Depends(get_db)):
    return CompanyService(db).get(company_id)


@app.post("/api/v1/companies/{company_id}/report", response_model=ReportOut)
def generate_report(company_id: UUID, db: Session = Depends(get_db)):
    return ReportService().generate(CompanyService(db).get(company_id))


@app.post("/api/v1/agent/chat", response_model=ChatResponse)
def agent_chat(request: ChatRequest, db: Session = Depends(get_db)):
    return EnterpriseAgent(db).ask(request.message, request.company_id)


@app.get("/api/v1/dashboard/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)):
    return DashboardService(db).stats()
