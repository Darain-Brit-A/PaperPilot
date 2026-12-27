import psycopg
from psycopg.rows import dict_row

from . import config


def connect(url: str | None = None) -> psycopg.Connection:
    # prepare_threshold=None: Supabase's transaction pooler rejects prepared statements.
    return psycopg.connect(url or config.database_url(), autocommit=True, row_factory=dict_row, prepare_threshold=None)


def apply_schema(conn: psycopg.Connection) -> None:
    conn.execute((config.ROOT / "schema.sql").read_text(encoding="utf-8"))


def vec(values) -> str:
    """pgvector literal; bind as %s::vector."""
    return "[" + ",".join(f"{v:.6f}" for v in values) + "]"
