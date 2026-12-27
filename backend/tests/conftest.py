import os

import psycopg
import pytest

URL = os.environ.get("TEST_DATABASE_URL", "postgresql://paperpilot:paperpilot@localhost:54329/paperpilot_test")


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
