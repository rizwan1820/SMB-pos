from logging.config import fileConfig
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from alembic import context
from app.database.base import Base
from app.database.m0_test_guard import M0GuardError, check_url, load_test_settings, verify_connection
import app.models  # noqa: F401

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

def approved_m0_url() -> str:
    if os.getenv("M0_TEST_MODE") != "1":
        raise M0GuardError("M0 migration requires explicit test mode")
    settings = load_test_settings()
    raw_url = settings.get("M0_TEST_DATABASE_URL", "")
    check_url(raw_url, "smb_pos_m0_migrator")
    return raw_url

target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    context.configure(
        url=approved_m0_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    raw_url = approved_m0_url()
    verify_connection(raw_url, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"), connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection, target_metadata=target_metadata
            )

            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
