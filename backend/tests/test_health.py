from fastapi.testclient import TestClient

from paperpilot.api import create_app


def test_health_needs_no_secrets(conn, db_url):
    with TestClient(create_app(database_url=db_url)) as client:
        r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["llm"] == "demo"


def test_schema_has_rls_on_every_table(conn):
    off = conn.execute("select tablename from pg_tables where schemaname='public' and not rowsecurity").fetchall()
    assert off == []
