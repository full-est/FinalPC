FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY alembic.ini .
COPY migrations ./migrations
COPY src ./src

FROM base AS tests
COPY requirements-dev.txt pytest.ini ./
RUN pip install -r requirements-dev.txt
COPY tests ./tests
CMD ["python", "-m", "pytest", "-q"]

FROM base AS runtime
EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && if [ \"$SEED_DEMO\" = true ]; then python -m src.seed; fi && exec uvicorn src.main:app --host 0.0.0.0 --port 8000"]
