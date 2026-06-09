#!/usr/bin/env python3
import os
import glob
import psycopg2
from psycopg2 import sql

DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", 5432)),
    "dbname":   os.getenv("POSTGRES_DB", "piscineds"),
    "user":     os.getenv("POSTGRES_USER", "fmauguin"),
    "password": os.getenv("DB_password", ""),
}

CSV_DIR = os.path.join(os.path.dirname(__file__), "subject", "customer")

# Six distinct PostgreSQL types:
#   TIMESTAMPTZ  VARCHAR  INTEGER  NUMERIC  BIGINT  UUID
CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS {table} (
    event_time   TIMESTAMPTZ    NOT NULL,
    event_type   VARCHAR(50)    NOT NULL,
    product_id   INTEGER        NOT NULL,
    price        NUMERIC(10, 2) NOT NULL,
    user_id      BIGINT         NOT NULL,
    user_session UUID           NOT NULL
);
"""


def create_and_load(conn, csv_path: str) -> None:
    table = os.path.splitext(os.path.basename(csv_path))[0]
    with conn.cursor() as cur:
        cur.execute(sql.SQL(CREATE_TABLE).format(table=sql.Identifier(table)))

        # Skip if the table was already populated (idempotent re-runs)
        cur.execute(
            sql.SQL("SELECT EXISTS (SELECT 1 FROM {table} LIMIT 1)").format(
                table=sql.Identifier(table)
            )
        )
        if cur.fetchone()[0]:
            print(f"  [{table}] already loaded, skipping")
            conn.rollback()
            return

        with open(csv_path, "r") as f:
            cur.copy_expert(
                sql.SQL(
                    "COPY {table} FROM STDIN WITH (FORMAT csv, HEADER true)"
                ).format(table=sql.Identifier(table)),
                f,
            )

        conn.commit()

        cur.execute(
            sql.SQL("SELECT COUNT(*) FROM {table}").format(
                table=sql.Identifier(table)
            )
        )
        print(f"  [{table}] {cur.fetchone()[0]:,} rows loaded")


def main() -> None:
    csv_files = sorted(glob.glob(os.path.join(CSV_DIR, "*.csv")))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {CSV_DIR}")

    print(f"Connecting to {DB_CONFIG['dbname']}@{DB_CONFIG['host']}:{DB_CONFIG['port']} …")
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        for csv_path in csv_files:
            print(f"Processing {os.path.basename(csv_path)} …")
            create_and_load(conn, csv_path)
    finally:
        conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
