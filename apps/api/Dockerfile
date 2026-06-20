FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_SYSTEM_PYTHON=1

WORKDIR /app/apps/api

RUN pip install --no-cache-dir uv

COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY apps/api/src ./src

ENV PYTHONPATH=/app/apps/api/src
EXPOSE 8020

CMD ["python", "-m", "uvicorn", "xiaosu_api.main:app", "--host", "0.0.0.0", "--port", "8020"]
