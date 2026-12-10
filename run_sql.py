"""
run_sql.py — Applies db/mysql/*.sql in order (MySQL 8+).
Run: python run_sql.py
"""
import sys

import mysql.connector

import config

SQL_FILES = [
    "db/mysql/01_schema.sql",
    "db/mysql/02_triggers.sql",
    "db/mysql/03_functions.sql",
    "db/mysql/04_procedures.sql",
    "db/mysql/05_sample_data.sql",
]


def _strip_leading_sql_comments(stmt: str) -> str:
    """Remove blank lines and full-line -- comments so blocks with headers still execute."""
    lines = stmt.splitlines()
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s or s.startswith("--"):
            i += 1
            continue
        break
    return "\n".join(lines[i:]).strip()


def execute_mysql_script(conn, text):
    """Execute a script that may use DELIMITER switches (triggers/procedures)."""
    cur = conn.cursor()
    delimiter = ";"
    buffer = []

    def flush_buffer():
        nonlocal buffer
        if not buffer:
            return
        stmt = _strip_leading_sql_comments("\n".join(buffer).strip())
        buffer = []
        if not stmt:
            return
        cur.execute(stmt)

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.upper().startswith("DELIMITER "):
            flush_buffer()
            delimiter = stripped.split(None, 1)[1].strip()
            continue
        buffer.append(line)
        if stripped.endswith(delimiter):
            raw = "\n".join(buffer)
            stmt = _strip_leading_sql_comments(raw[: -len(delimiter)].strip())
            buffer = []
            if stmt:
                cur.execute(stmt)

    flush_buffer()
    conn.commit()


def run_file(conn, filepath):
    print(f"\n{'='*60}")
    print(f"  Running: {filepath}")
    print(f"{'='*60}")

    with open(filepath, "r", encoding="utf-8") as f:
        sql_text = f.read()

    try:
        execute_mysql_script(conn, sql_text)
        print("  OK — script applied.")
        return 0
    except mysql.connector.Error as e:
        print(f"  ERR | {e}")
        return 1


def main():
    print("\nShopNow — MySQL SQL runner")
    print(f"Connecting to {config.DB_USER}@{config.DB_HOST}:{config.DB_PORT} (database: {config.DB_NAME})\n")

    try:
        conn = mysql.connector.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci",
            autocommit=False,
        )
        print("Connected to MySQL successfully!")
    except mysql.connector.Error as e:
        print(f"Connection FAILED: {e}")
        print("\nCheck config.py (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD).")
        print("Note: 01_schema.sql creates database `ecommerce` if missing.")
        sys.exit(1)

    total_errors = 0
    try:
        for filepath in SQL_FILES:
            total_errors += run_file(conn, filepath)
    finally:
        conn.close()

    print(f"\n{'='*60}")
    if total_errors == 0:
        print("  ALL SCRIPTS COMPLETED SUCCESSFULLY!")
        print("  You can now run:  python app.py")
    else:
        print(f"  COMPLETED WITH {total_errors} ERROR(S). Review output above.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
