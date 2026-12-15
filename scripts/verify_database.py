import os

import psycopg
from dotenv import load_dotenv


def main() -> None:
    load_dotenv()
    database_url = os.getenv("MIGRATION_DATABASE_URL") or os.environ["DATABASE_URL"]
    with psycopg.connect(database_url) as conn:
        versions = [
            row[0]
            for row in conn.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            ).fetchall()
        ]
        table_count = conn.execute(
            """
            SELECT count(1)
            FROM information_schema.tables
            WHERE table_schema = %s
              AND table_name = ANY(%s)
            """,
            ("public", ["document_events", "documents", "schema_migrations"]),
        ).fetchone()[0]
    print(f"migrations={versions}")
    print(f"expected_tables={table_count}")


if __name__ == "__main__":
    main()
