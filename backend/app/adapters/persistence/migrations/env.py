"""Alembic environment. Uses the connection passed by `migrate()`, or Settings for the CLI."""

from alembic import context
from sqlalchemy import Connection

from app.adapters.persistence.models import Base


def _run(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,  # SQLite cannot ALTER most things; batch mode recreates tables
    )
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is not None:
    _run(connection)
else:  # `uv run alembic ...` from the command line
    from app.adapters.persistence.database import create_db_engine
    from app.config import Settings

    engine = create_db_engine(Settings().database_path)
    with engine.begin() as cli_connection:
        _run(cli_connection)
