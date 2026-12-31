FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VERSION=2.3.3 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "poetry==${POETRY_VERSION}"

WORKDIR /workspace/backend

# Instalar dependencias Python desde pyproject.toml + poetry.lock
COPY backend/pyproject.toml backend/poetry.lock ./
RUN poetry install --no-root --only main

# Copiar planillas CAPSF en la raíz de /workspace para que seed.py las resuelva
COPY Planilla_Items_Ene2026.xls /workspace/Planilla_Items_Ene2026.xls
COPY ["DO1 ECHEVERRIA.xlsx", "/workspace/DO1 ECHEVERRIA.xlsx"]

# Copiar código fuente y scripts del backend
COPY backend/app ./app
COPY backend/scripts ./scripts

EXPOSE 8000

CMD ["sh", "-c", "python scripts/seed.py --if-empty && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
