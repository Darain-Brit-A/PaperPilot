import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.lstrip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load_dotenv()


def get(name: str, default: str = "") -> str:
    return os.environ.get(name) or default


def database_url() -> str:
    return get("DATABASE_URL", "postgresql://paperpilot:paperpilot@localhost:54329/paperpilot")
