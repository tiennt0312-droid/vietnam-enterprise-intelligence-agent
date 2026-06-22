FROM python:3.11-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN addgroup --system app && adduser --system --ingroup app app
COPY pyproject.toml README.md ./
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini streamlit_app.py ./
RUN pip install --upgrade pip && pip install .
USER app
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

