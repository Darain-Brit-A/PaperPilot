from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import config, db


def create_app(database_url: str | None = None) -> FastAPI:
    url = database_url or config.database_url()

    @asynccontextmanager
    async def lifespan(app):
        with db.connect(url) as conn:
            db.apply_schema(conn)
        yield

    app = FastAPI(title="PaperPilot", lifespan=lifespan)

    @app.get("/health")
    def health():
        with db.connect(url) as conn:
            conn.execute("select 1")
        return {"ok": True, "llm": "groq" if config.get("GROQ_API_KEY") else "demo"}

    return app
