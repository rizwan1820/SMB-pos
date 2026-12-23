from logging.config import fileConfig
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from alembic import context
from app.database.base import Base
from app.database.sku_migration_guard import prevent_unsafe_initial_sku_seed
from app.database.m0_test_guard import M0GuardError, check_url, load_test_settings, verify_connection
from app.database.m0_runner_guard import require_runner, runner_url, verify_runner
from app.database.local_benchmark_guard import (
    MIGRATOR,
    check_local_url,
    verify_local_connection,
)
from app.database.rev005_verification_guard import (
    check_rev005_url,
    verify_rev005_connection,
)

import app.models  # noqa: F401

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

def approved_m0_url() -> str:
    if os.getenv("REV005_VERIFY_MODE") == "1":
        raw_url = os.getenv("REV005_MIGRATOR_URL", "")
        check_rev005_url(raw_url)
        return raw_url

    if os.getenv("LOCAL_BENCHMARK_MODE") == "1":
        raw_url = os.getenv("LOCAL_BENCHMARK_MIGRATOR_URL", "")
        check_local_url(raw_url, MIGRATOR)
        return raw_url

    if os.getenv("M0_RUNNER_TEST_MODE") == "1":
        require_runner()
        database = os.getenv("M0_RUNNER_DATABASE")
        if database not in {"m0_upgrade", "m0_restore"}:
            raise M0GuardError("Unexpected runner migration target")
        return runner_url(database)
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
    if os.getenv("REV005_VERIFY_MODE") == "1":
        raise M0GuardError("REV005 requires online verification")

    if os.getenv("LOCAL_BENCHMARK_MODE") == "1":
        raise M0GuardError("Local benchmark requires online verification")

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
    runner = os.getenv("M0_RUNNER_TEST_MODE") == "1"
    local = os.getenv("LOCAL_BENCHMARK_MODE") == "1"

    rev005 = os.getenv("REV005_VERIFY_MODE") == "1"

    if rev005:
        check_rev005_url(raw_url)
    elif local:
        verify_local_connection(raw_url, MIGRATOR)
    elif runner:
        verify_runner(raw_url, database=os.environ["M0_RUNNER_DATABASE"], role="m0_migrator")
    else:
        verify_connection(raw_url, "smb_pos_m0_migrator")
    engine = create_engine(make_url(raw_url).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "disable" if (runner or local or rev005) else "require", "connect_timeout": 8})
    try:
        with engine.connect() as connection:
            if rev005:
                verify_rev005_connection(connection, raw_url)

            context.configure(
                connection=connection, target_metadata=target_metadata
            )

            with context.begin_transaction():
                prevent_unsafe_initial_sku_seed(connection)
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
