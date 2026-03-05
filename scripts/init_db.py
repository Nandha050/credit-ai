"""Initialize the PostgreSQL database by running the SQL schema."""

import sys
import psycopg2
from pathlib import Path

SCHEMA_PATH = Path(__file__).parent.parent / "database" / "schema.sql"

# Default connection params — override via env vars or CLI args
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "credit_ai",
    "user": "credit_user",
    "password": "credit_pass",
}


def init_db():
    print(f"Connecting to PostgreSQL at {DB_CONFIG['host']}:{DB_CONFIG['port']}...")
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = True
    cur = conn.cursor()

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    print(f"Executing schema from {SCHEMA_PATH}...")
    cur.execute(schema_sql)

    print("✅ Database schema created successfully!")
    cur.close()
    conn.close()


if __name__ == "__main__":
    try:
        init_db()
    except Exception as e:
        print(f"❌ Database initialization failed: {e}", file=sys.stderr)
        sys.exit(1)
