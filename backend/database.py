import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent
DEFAULT_SQLITE_URL = f"sqlite:///{(BACKEND_DIR / 'farmer.db').as_posix()}"


def _resolve_database_url() -> tuple[str, dict]:
    """Use DATABASE_URL if configured and reachable within 3s; otherwise fall back to SQLite."""
    raw_url = (os.getenv("DATABASE_URL") or "").strip()

    if not raw_url:
        logger.info("DATABASE_URL not set; using local SQLite fallback at %s", DEFAULT_SQLITE_URL)
        return DEFAULT_SQLITE_URL, {"check_same_thread": False}

    if raw_url.startswith("sqlite"):
        return raw_url, {"check_same_thread": False}

    # Probe PostgreSQL / remote DB with a short timeout to avoid 15-20s startup freezes.
    probe_args = {"connect_timeout": 3} if "postgres" in raw_url else {}
    try:
        probe_engine = create_engine(
            raw_url,
            pool_pre_ping=True,
            pool_recycle=300,
            connect_args=probe_args,
        )
        with probe_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        probe_engine.dispose()
        return raw_url, probe_args
    except Exception as exc:
        logger.warning(
            "Primary DATABASE_URL unreachable (%s); falling back to local SQLite: %s",
            type(exc).__name__,
            DEFAULT_SQLITE_URL,
        )
        return DEFAULT_SQLITE_URL, {"check_same_thread": False}


DATABASE_URL, _CONNECT_ARGS = _resolve_database_url()
IS_SQLITE = DATABASE_URL.startswith("sqlite")

engine_kwargs = {"pool_pre_ping": True, "connect_args": _CONNECT_ARGS}
if not IS_SQLITE:
    engine_kwargs["pool_recycle"] = 300

engine = create_engine(DATABASE_URL, **engine_kwargs)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()
