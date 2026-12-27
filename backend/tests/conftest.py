import os

import psycopg
import pytest

URL = os.environ.get("TEST_DATABASE_URL", "postgresql://paperpilot:paperpilot@127.0.0.1:54329/paperpilot_test")


@pytest.fixture(scope="session")
def db_url():
    base, name = URL.rsplit("/", 1)
    with psycopg.connect(f"{base}/postgres", autocommit=True, connect_timeout=5) as c:
        if not c.execute("select 1 from pg_database where datname=%s", [name]).fetchone():
            c.execute(f'create database "{name}"')
    return URL


@pytest.fixture
def conn(db_url):
    from paperpilot import db

    with db.connect(db_url) as c:
        c.execute("drop schema public cascade; create schema public")
        db.apply_schema(c)
        yield c


class FixtureParser:
    """Parser seam fake: the "PDF" is %PDF- followed by page texts separated by form feeds."""

    def parse(self, pdf: bytes) -> list[str]:
        if not pdf.startswith(b"%PDF-"):
            raise ValueError("not a pdf")
        body = pdf[5:].decode()
        if body == "corrupt":
            raise ValueError("corrupt")
        return body.split("\f")


def fake_pdf(*pages: str) -> bytes:
    return b"%PDF-" + "\f".join(pages).encode()


@pytest.fixture
def client(conn, db_url):
    from fastapi.testclient import TestClient
    from paperpilot.api import create_app
    from paperpilot.embed import HashEmbedder
    from paperpilot.llm import FakeLLM

    with TestClient(create_app(database_url=db_url, embedder=HashEmbedder(), llm=FakeLLM()), base_url="http://localhost") as c:
        yield c


@pytest.fixture
def work(conn):
    """Run the worker until the queue is empty."""
    from paperpilot.embed import HashEmbedder
    from paperpilot.worker import process_one

    def run():
        while process_one(conn, FixtureParser(), HashEmbedder()):
            pass

    return run
