"""Read-only/rollback invitation isolation probe on guarded SMB-POS-TEST."""

from uuid import uuid4

import psycopg
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.database.m0_test_guard import load_test_settings, verify_connection
from tests.m1.link_test_profiles import ACCOUNTS


def denied(conn, statement: str, params: tuple) -> None:
    try:
        with conn.transaction():
            conn.execute(statement, params)
    except psycopg.Error as exc:
        if exc.sqlstate not in {"42501", "P0001"}:
            raise
    else:
        raise RuntimeError("Non-owner runtime write unexpectedly succeeded")


def main() -> None:
    settings = load_test_settings()
    verify_connection(settings["M0_TEST_DATABASE_URL"], "smb_pos_m0_migrator")
    raw = settings["M0_TEST_RUNTIME_DATABASE_URL"]
    verify_connection(raw, "smb_pos_m0_runtime")
    engine = create_engine(make_url(settings["M0_TEST_DATABASE_URL"]).set(drivername="postgresql+psycopg"),
                           connect_args={"sslmode": "require", "connect_timeout": 8})
    try:
        with engine.connect() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            if db.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one() != "e05f60718293":
                raise RuntimeError("Guarded invitation revision mismatch")
            for _, _, business_id, _ in ACCOUNTS:
                if db.execute(text("SELECT seat_cap FROM public.businesses WHERE id=:id"),
                              {"id": business_id}).scalar_one() != 5:
                    raise RuntimeError("Approved synthetic seat capacity mismatch")
            db.rollback()
    finally:
        engine.dispose()

    conninfo = make_url(raw).set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(conninfo, autocommit=True, sslmode="require", connect_timeout=8) as conn:
        for actor_id, _, business_id, _ in ACCOUNTS:
            sibling_id = next(item[2] for item in ACCOUNTS if item[2] != business_id)
            with conn.transaction():
                if conn.execute("SELECT count(*) FROM public.businesses").fetchone() != (0,):
                    raise RuntimeError("Missing context exposed business capacity")
                if conn.execute("SELECT count(*) FROM public.employee_invitations").fetchone() != (0,):
                    raise RuntimeError("Missing context exposed invitations")
                conn.execute("SELECT set_config('app.actor_id',%s,true)", (str(actor_id),))
                conn.execute("SELECT set_config('app.business_id',%s,true)", (str(business_id),))
                if conn.execute("SELECT seat_cap FROM public.businesses WHERE id=%s", (business_id,)).fetchone() != (5,):
                    raise RuntimeError("Tenant seat capacity unavailable")
                if conn.execute("SELECT seat_cap FROM public.businesses WHERE id=%s", (sibling_id,)).fetchone():
                    raise RuntimeError("Sibling seat capacity exposed")
                role_id = conn.execute("SELECT role_id FROM public.profiles WHERE id=%s", (actor_id,)).fetchone()[0]
                denied(conn, "UPDATE public.businesses SET seat_cap=999 WHERE id=%s", (business_id,))
                denied(conn, "INSERT INTO public.profiles(id,business_id,role_id,name,status,email) "
                             "VALUES (%s,%s,%s,'Uninvited','active','uninvited@example.invalid')",
                       (uuid4(), business_id, role_id))
            with conn.transaction():
                if conn.execute("SELECT nullif(current_setting('app.business_id',true),'')").fetchone() != (None,):
                    raise RuntimeError("Tenant context leaked on pooled connection reuse")
    print("PASS: guarded e05 revision, approved caps, non-owner missing/cross-tenant denial, "
          "seat/profile write denial and transaction-local context")


if __name__ == "__main__":
    main()
