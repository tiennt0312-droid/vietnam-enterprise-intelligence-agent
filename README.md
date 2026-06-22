# Vietnam Enterprise Intelligence Agent

An API-first enterprise research platform that finds Vietnamese companies, ingests related public news, builds a pgvector knowledge base, and generates evidence-grounded intelligence reports and conversational analysis.

> Portfolio project: public-source research assistance only. It is not an official business registry, regulated credit rating, or investment recommendation. Verify legal and financial facts with authoritative sources.

## What this demonstrates

- Data engineering: idempotent extract/clean/load pipeline, lineage, pipeline-run auditing, PostgreSQL modeling
- AI engineering: OpenAI structured synthesis, embeddings, RAG, LangGraph workflow, safe no-key fallback
- Backend: FastAPI, layered services, repository pattern, typed schemas, centralized error handling and JSON logs
- Full-stack data app: polished Streamlit search, report, chat, and operations dashboard
- Platform engineering: pgvector, Alembic, Docker Compose, health checks, GitHub Actions, tests

## Product tour

The Streamlit application provides four workspaces:

1. **Company Search** — search by Vietnamese tax code or legal/trading name; local data is preferred and public-web discovery enriches misses.
2. **Intelligence Report** — overview, business and industry analysis, regulatory/operational/market risks, news digest, and a clearly caveated AI credit opinion.
3. **AI Agent** — LangGraph retrieves evidence from pgvector before answering questions about factories, adverse news, activities, or industry position.
4. **Data Dashboard** — company, article, and vector counts plus the latest ETL state and live architecture view.

![UI preview](docs/screenshots/ui-preview.png)

_The image above is a portfolio UI preview. Capture live screenshots after deployment using the instructions below._

## Architecture

```mermaid
flowchart LR
    WEB[Public company sources + news RSS] --> ETL[Clean and deduplicate ETL]
    ETL --> PG[(PostgreSQL)]
    ETL --> OAI[Embedding service]
    OAI --> V[(pgvector)]
    UI[Streamlit] --> API[FastAPI]
    API --> PG
    API --> AGENT[LangGraph RAG agent]
    V --> AGENT
    AGENT --> LLM[OpenAI]
```

See [docs/architecture.md](docs/architecture.md) for data lineage and component boundaries, and [docs/database-schema.md](docs/database-schema.md) for the relational/vector schema.

## Repository layout

```text
.
├── src/
│   ├── api/                 # FastAPI routes and exception boundary
│   ├── core/                # Settings, logging, domain exceptions
│   ├── db/                  # SQLAlchemy session and PostgreSQL models
│   ├── etl/                 # Collect, clean, load, chunk, embed
│   ├── repositories/        # Persistence abstractions
│   ├── services/            # Search, report, RAG agent, dashboard
│   └── ui/                  # Streamlit application and API client
├── migrations/              # Alembic database migrations
├── db/init.sql              # PostgreSQL extensions
├── tests/                   # Unit tests
├── docs/                    # Architecture and screenshots
├── .github/workflows/ci.yml
├── Dockerfile
└── docker-compose.yml
```

## Quick start with Docker

Requirements: Docker Desktop and Docker Compose v2.

```bash
cp .env.example .env
# Add OPENAI_API_KEY to .env for AI generation; the app still runs without it.
docker compose up --build
```

Open:

- Streamlit: http://localhost:8501
- FastAPI docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

Seed two clearly marked demo companies:

```bash
docker compose exec api python -m src.etl.cli seed
```

Collect current public sources and generate vectors:

```bash
docker compose --profile etl run --rm etl
```

## Run without Docker

The Streamlit app defaults to standalone mode, so PostgreSQL, FastAPI, and Docker are not required:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Open http://localhost:8501. Public search and deterministic reports work without an API key. Add `OPENAI_API_KEY` to `.env` to enable AI-generated Vietnamese reports and chat.

## Deploy to Streamlit Community Cloud

1. Push this repository to GitHub.
2. In Streamlit Community Cloud choose **Create app**, select the repository and branch, and set the entrypoint to `streamlit_app.py`.
3. In **Advanced settings → Secrets**, optionally add:

```toml
OPENAI_API_KEY = "your-key"
STANDALONE_MODE = true
```

4. Deploy. The included `requirements.txt` and `.streamlit/config.toml` are ready for the cloud builder.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env              # change db host from db to localhost
alembic upgrade head
uvicorn src.api.main:app --reload
streamlit run streamlit_app.py
```

Run quality checks:

```bash
ruff check .
pytest --cov=src
```

## API examples

```bash
curl "http://localhost:8000/api/v1/companies/search?q=0300588569"
curl -X POST "http://localhost:8000/api/v1/agent/chat" \
  -H "Content-Type: application/json" \
  -d '{"message":"Find negative news about the selected company"}'
```

Interactive request/response documentation is available at `/docs`.

## Production deployment

1. Provision PostgreSQL 16 with `vector` enabled; use a managed secret for `DATABASE_URL` and `OPENAI_API_KEY`.
2. Build the single image and deploy separate API, Streamlit, migration, and scheduled ETL processes using the commands in `docker-compose.yml`.
3. Put API/UI behind TLS, restrict CORS, and add SSO or an identity-aware proxy.
4. Run `alembic upgrade head` as a release job. Run ETL on a scheduler with concurrency disabled per dataset.
5. Add rate limiting, source-specific usage policies, secret rotation, database backups, and observability before real decision workflows.

For a small public demo, Render/Railway/Fly.io can host the two web processes and a managed PostgreSQL/pgvector database. Container platforms such as Cloud Run, ECS, or Azure Container Apps fit the same split-process design.

## Capturing real screenshots

After the stack is running and seeded, visit each page at 1440 × 1000 browser resolution and save captures to `docs/screenshots/`. Never include API keys or private company data. Replace `ui-preview.png` with the live search page capture and add `report.png`, `agent.png`, and `dashboard.png` as desired.

## Design notes and limitations

- Public web interfaces can change or throttle. `PublicWebSearchService` is deliberately isolated so official/licensed providers can replace it without changing application logic.
- Google News RSS links are discovery references; production ingestion should respect publisher terms and robots policies.
- The deterministic embedding fallback is for local demos only. Configure OpenAI embeddings for semantic retrieval.
- Credit language is explicitly caveated. Production credit decisions require verified financials, explainability review, human approval, and applicable regulatory controls.

## License

MIT — see [LICENSE](LICENSE).
