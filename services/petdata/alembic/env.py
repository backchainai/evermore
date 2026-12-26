"""Alembic async migration environment for petdata.

The database URL is resolved from petdata settings (PETDATA_DATABASE_URL) and
coerced to the asyncpg driver, so it always matches the application's runtime
connection.
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import URL, Connection, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from alembic.util import CommandError
from petdata.config import get_settings
from petdata.models.base import Base, _async_url

# Import all ORM models so Base.metadata is fully populated for autogenerate.
from petdata.models import tables as _tables  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _async_db_url() -> URL:
    """Resolve the asyncpg database URL from petdata settings."""
    url = _async_url(get_settings().database_url.get_secret_value())
    try:
        # A second @ means an unencoded character, so the host would be wrong.
        if url.count("@") > 1:
            raise ValueError
        return make_url(url)
    except (ArgumentError, ValueError):
        raise CommandError("The database URL is not valid.") from None


def run_migrations_offline() -> None:
    """Run migrations without a live DB connection (renders SQL)."""
    context.configure(
        url=_async_db_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = create_async_engine(_async_db_url(), poolclass=pool.NullPool)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
