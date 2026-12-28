from fastapi.testclient import TestClient

from paperpilot.api import create_app
from paperpilot.embed import HashEmbedder


def test_health_needs_no_secrets(conn, db_url, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)  # a developer's own .env must not matter
    with TestClient(create_app(database_url=db_url, embedder=HashEmbedder()), base_url="http://localhost") as client:
        r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["llm"] == "demo"


def test_schema_has_rls_on_every_table(conn):
    off = conn.execute("select tablename from pg_tables where schemaname='public' and not rowsecurity").fetchall()
    assert off == []
