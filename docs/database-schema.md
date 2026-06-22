# Database schema

| Table | Purpose | Key relationships |
|---|---|---|
| `companies` | Canonical enterprise profile and raw provenance | One-to-many articles and chunks |
| `articles` | Deduplicated related public news | Belongs to a company; URL unique |
| `document_chunks` | RAG-ready evidence with 1,536-dimension vectors | Optional company/article lineage |
| `pipeline_runs` | ETL operational audit trail | Independent run history |

The `document_chunks.embedding` column uses pgvector and an HNSW cosine index. Company names and tax codes are indexed for search. Article URLs are unique so repeated ETL runs update instead of duplicating records.

The authoritative executable schema is [the initial Alembic migration](../migrations/versions/001_initial.py), backed by the typed SQLAlchemy models in `src/db/models.py`.
