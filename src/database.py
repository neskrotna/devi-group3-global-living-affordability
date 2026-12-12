import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")


def get_database_config() -> dict:
    """Return PostgreSQL connection configuration."""

    required_variables = [
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
    ]

    missing_variables = [
        name
        for name in required_variables
        if not os.getenv(name)
    ]

    if missing_variables:
        raise RuntimeError(
            "Missing database configuration: "
            + ", ".join(missing_variables)
        )

    return {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": int(os.getenv("POSTGRES_PORT", "5433")),
        "dbname": os.environ["POSTGRES_DB"],
        "user": os.environ["POSTGRES_USER"],
        "password": os.environ["POSTGRES_PASSWORD"],
        "connect_timeout": 10,
    }


def get_connection() -> psycopg.Connection:
    """Create and return a PostgreSQL connection."""

    return psycopg.connect(**get_database_config())


def test_connection() -> None:
    """Verify connectivity and inspect available tables."""

    with get_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute("SELECT current_database();")
            database_name = cursor.fetchone()[0]

            cursor.execute("SHOW server_version;")
            version = cursor.fetchone()[0]

            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name;
            """)

            tables = cursor.fetchall()

    print("PostgreSQL connection successful!")
    print(f"Database: {database_name}")
    print(f"PostgreSQL version: {version}")

    print("\nAvailable tables:")

    for (table_name,) in tables:
        print(f"  - {table_name}")


if __name__ == "__main__":
    test_connection()