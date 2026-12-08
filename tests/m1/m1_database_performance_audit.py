from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import (
    load_test_settings,
    verify_connection,
)


QUERIES = {
    "MIGRATION REVISION": """
        SELECT version_num
        FROM public.alembic_version
    """,

    "TABLE STATISTICS": """
        SELECT
            relname AS table_name,
            n_live_tup AS estimated_rows,
            n_dead_tup AS dead_rows,
            seq_scan,
            idx_scan,
            pg_size_pretty(
                pg_total_relation_size(relid)
            ) AS total_size,
            last_analyze,
            last_autoanalyze
        FROM pg_stat_user_tables
        WHERE schemaname = 'public'
        ORDER BY pg_total_relation_size(relid) DESC
    """,

    "INDEX INVENTORY": """
        SELECT
            tablename,
            indexname,
            indexdef
        FROM pg_indexes
        WHERE schemaname = 'public'
        ORDER BY tablename, indexname
    """,

    "INDEX USAGE": """
        SELECT
            relname AS table_name,
            indexrelname AS index_name,
            idx_scan,
            idx_tup_read,
            idx_tup_fetch,
            pg_size_pretty(
                pg_relation_size(indexrelid)
            ) AS index_size
        FROM pg_stat_user_indexes
        WHERE schemaname = 'public'
        ORDER BY relname, idx_scan DESC
    """,

    "FOREIGN KEYS": """
        SELECT
            c.conrelid::regclass AS table_name,
            c.conname AS constraint_name,
            pg_get_constraintdef(c.oid) AS definition
        FROM pg_constraint c
        JOIN pg_namespace n
            ON n.oid = c.connamespace
        WHERE n.nspname = 'public'
          AND c.contype = 'f'
        ORDER BY c.conrelid::regclass::text, c.conname
    """,

    "RLS CONFIGURATION": """
        SELECT
            c.relname AS table_name,
            c.relrowsecurity AS rls_enabled,
            c.relforcerowsecurity AS rls_forced
        FROM pg_class c
        JOIN pg_namespace n
            ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relkind = 'r'
        ORDER BY c.relname
    """,

    "RLS POLICIES": """
        SELECT
            tablename,
            policyname,
            cmd,
            qual,
            with_check
        FROM pg_policies
        WHERE schemaname = 'public'
        ORDER BY tablename, policyname
    """,

    "DATABASE STATISTICS": """
        SELECT
            numbackends,
            xact_commit,
            xact_rollback,
            blks_read,
            blks_hit,
            deadlocks,
            stats_reset
        FROM pg_stat_database
        WHERE datname = current_database()
    """,
}


def main():
    settings = load_test_settings()
    raw = settings["M0_TEST_DATABASE_URL"]

    verify_connection(raw, "smb_pos_m0_migrator")

    engine = create_engine(
        make_url(raw).set(
            drivername="postgresql+psycopg"
        ),
        connect_args={
            "sslmode": "require",
            "connect_timeout": 8,
        },
        hide_parameters=True,
    )

    try:
        with engine.connect() as conn:
            conn.execute(
                text("SET TRANSACTION READ ONLY")
            )
            conn.execute(
                text("SET LOCAL statement_timeout = '15s'")
            )

            for heading, query in QUERIES.items():
                print(f"\n{'=' * 70}")
                print(heading)
                print("=" * 70)

                result = conn.execute(text(query))

                for row in result.mappings():
                    print(dict(row))

            conn.rollback()

        print("\nPASS: Guarded read-only database audit")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()