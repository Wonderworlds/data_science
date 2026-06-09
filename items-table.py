#!/usr/bin/env python3
import os
import psycopg2
from psycopg2 import sql

DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", 5432)),
    "dbname":   os.getenv("POSTGRES_DB", "piscineds"),
    "user":     os.getenv("POSTGRES_USER", "fmauguin"),
    "password": os.getenv("DB_password", ""),
}

CSV_PATH = os.path.join(os.path.dirname(__file__), "subject", "item", "item.csv")

# Four distinct PostgreSQL types: INTEGER  BIGINT  TEXT  VARCHAR
CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS items (
    product_id    INTEGER       NOT NULL,
    category_id   BIGINT        NOT NULL,
    category_code TEXT,
    brand         VARCHAR(100)
);
"""


def create_and_load(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(CREATE_TABLE)

        cur.execute("SELECT EXISTS (SELECT 1 FROM items LIMIT 1)")
        if cur.fetchone()[0]:
            print("  [items] already loaded, skipping")
            conn.rollback()
            return

        with open(CSV_PATH, "r") as f:
            # NULL '' treats empty CSV fields as SQL NULL
            cur.copy_expert(
                "COPY items FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')",
                f,
            )

        conn.commit()

        cur.execute("SELECT COUNT(*) FROM items")
        print(f"  [items] {cur.fetchone()[0]:,} rows loaded")


def main() -> None:
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

    print(f"Connecting to {DB_CONFIG['dbname']}@{DB_CONFIG['host']}:{DB_CONFIG['port']} …")
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        create_and_load(conn)
    finally:
        conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
