from pathlib import Path

import pyarrow.parquet as pq
from psycopg import sql

from src.database import get_connection


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEANED_DIR = PROJECT_ROOT / "data" / "cleaned"


def load_records(filename: str) -> list[dict]:
    """Read cleaned Parquet records as Python dictionaries."""

    path = CLEANED_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    return pq.read_table(path).to_pylist()


def extract_countries(*datasets: list[dict]) -> list[dict]:
    """Extract unique country codes from all datasets."""

    countries = {}

    for dataset in datasets:
        for record in dataset:
            code = record["country_code"]
            name = record["country"]

            if not code or not name or not name.strip():
                raise ValueError(
                    "Missing country code or country name."
                )

            if code not in countries:
                countries[code] = name

    return [
        {
            "country_code": code,
            "country_name": name,
        }
        for code, name in sorted(countries.items())
    ]


def upsert_records(
    cursor,
    table_name: str,
    records: list[dict],
    primary_keys: tuple[str, ...],
) -> int:
    """Insert records or update existing records."""

    if not records:
        return 0

    columns = list(records[0].keys())

    update_columns = [
        column
        for column in columns
        if column not in primary_keys
    ]

    query = sql.SQL("""
        INSERT INTO {table} ({columns})
        VALUES ({placeholders})
        ON CONFLICT ({primary_keys})
        DO UPDATE SET {updates}
    """).format(
        table=sql.Identifier(table_name),

        columns=sql.SQL(", ").join(
            sql.Identifier(column)
            for column in columns
        ),

        placeholders=sql.SQL(", ").join(
            sql.Placeholder()
            for _ in columns
        ),

        primary_keys=sql.SQL(", ").join(
            sql.Identifier(key)
            for key in primary_keys
        ),

        updates=sql.SQL(", ").join(
            sql.SQL("{} = EXCLUDED.{}").format(
                sql.Identifier(column),
                sql.Identifier(column),
            )
            for column in update_columns
        ),
    )

    values = [
        tuple(record[column] for column in columns)
        for record in records
    ]

    cursor.executemany(query, values)

    return len(records)


def get_table_counts(cursor) -> dict:
    """Return record counts for all project tables."""

    tables = [
        "countries",
        "income",
        "property_prices",
        "cost_of_living",
    ]

    counts = {}

    for table in tables:
        query = sql.SQL(
            "SELECT COUNT(*) FROM {}"
        ).format(sql.Identifier(table))

        cursor.execute(query)
        counts[table] = cursor.fetchone()[0]

    return counts


def run_ingestion() -> None:
    """Load static reference datasets into PostgreSQL."""

    print("Starting static data ingestion...\n")

    cost_of_living = load_records(
        "cost_of_living.parquet"
    )

    income = load_records(
        "income.parquet"
    )

    property_prices = load_records(
        "property_prices.parquet"
    )

    countries = extract_countries(
        cost_of_living,
        income,
        property_prices,
    )

    print("Source datasets:")
    print(f"  Cost of living: {len(cost_of_living):,}")
    print(f"  Income: {len(income):,}")
    print(f"  Property prices: {len(property_prices):,}")
    print(f"  Unique countries: {len(countries):,}")

    with get_connection() as connection:
        with connection.cursor() as cursor:

            country_count = upsert_records(
                cursor,
                "countries",
                countries,
                ("country_code",),
            )

            income_count = upsert_records(
                cursor,
                "income",
                income,
                ("country_code",),
            )

            property_count = upsert_records(
                cursor,
                "property_prices",
                property_prices,
                ("country_code",),
            )

            counts = get_table_counts(cursor)

    print("\nRecords processed:")
    print(f"  Countries: {country_count:,}")
    print(f"  Income: {income_count:,}")
    print(f"  Property prices: {property_count:,}")

    print("\nDatabase record counts:")

    for table, count in counts.items():
        print(f"  {table}: {count:,}")

    print("\nStatic data ingestion completed successfully!")


if __name__ == "__main__":
    run_ingestion()