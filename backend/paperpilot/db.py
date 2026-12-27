import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import config


# prepare_threshold=None: Supabase's transaction pooler rejects prepared statements.
OPTIONS = {"autocommit": True, "row_factory": dict_row, "prepare_threshold": None}


def connect(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or config.database_url(), **OPTIONS)


def pool(url: str, size: int) -> ConnectionPool:
    # check: hosted Postgres drops idle connections, so test each one before handing it out.
    return ConnectionPool(url, kwargs=OPTIONS, min_size=1, max_size=size, check=ConnectionPool.check_connection, open=True)


def apply_schema(conn: psycopg.Connection) -> None:
    conn.execute((config.ROOT / "schema.sql").read_text(encoding="utf-8"))


def vec(values) -> str:
    """pgvector literal; bind as %s::vector."""
    return "[" + ",".join(f"{v:.6f}" for v in values) + "]"
