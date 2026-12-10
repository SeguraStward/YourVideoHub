"""Engine creation and schema migrations (ADR-0003: SQLite in WAL mode, Alembic)."""

from pathlib import Path
from sqlite3 import Connection as SQLiteConnection

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Connection, Engine, create_engine, event
from sqlalchemy.pool import ConnectionPoolEntry

from app.adapters.persistence.models import Base

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def create_db_engine(path: Path) -> Engine:
    path.parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: FastAPI may open and close a request's session on different
    # threads; each connection is still used by one request at a time.
    engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _configure(dbapi_connection: SQLiteConnection, _record: ConnectionPoolEntry) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")  # readers never block the writer
        cursor.execute("PRAGMA synchronous=NORMAL")  # safe with WAL, much faster
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")  # wait instead of 'database is locked'
        cursor.close()

    return engine


def alembic_config(connection: Connection | None = None) -> Config:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    config.attributes["connection"] = connection
    return config


def migrate(engine: Engine) -> None:
    """Bring the database schema up to date. Safe to run on every start."""
    with engine.begin() as connection:
        command.upgrade(alembic_config(connection), "head")


def check_models_match_migrations(engine: Engine) -> None:
    """Fail if a model changed without a migration (used by the test suite)."""
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    if diff:
        raise AssertionError(f"Models and migrations differ; add a migration: {diff}")
