# The API only: no Docling, no torch. Run the worker (python -m paperpilot.worker) on your own machine
# with the same DATABASE_URL.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 MODEL_CACHE=/app/models APP_ENV=production
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-group worker --no-install-project
COPY paperpilot paperpilot
COPY schema.sql ./
# Bake the embedding model into the image so the first request does not download it.
RUN /app/.venv/bin/python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir='/app/models')"
RUN useradd --no-create-home app && chmod -R a+rX /app/models
USER app
CMD ["sh", "-c", "/app/.venv/bin/uvicorn --factory paperpilot.api:create_app --host 0.0.0.0 --port ${PORT:-8000}"]
