"""Run the five DuckDB queries: python -m src.analytics."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import duckdb
import pandas as pd

from .preprocessing import PROJECT_ROOT

QUERIES = ["q1_student", "q2_country", "q3_relocation", "q4_home_benchmarks", "q5_family"]


def analyze(business_dir: Path = PROJECT_ROOT / "data/business", *, include_lower_quality: bool = False,
            country_codes: list[str] | None = None, city_names: list[str] | None = None) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Country/city filters apply to Q1–Q3; Q4–Q5 always evaluate Vienna."""
    business_dir = Path(business_dir)
    with duckdb.connect() as con:
        con.read_parquet(str(business_dir / "city_affordability.parquet")).create_view("cities")
        con.read_parquet(str(business_dir / "country_context.parquet")).create_view("countries")
        quality = "TRUE" if include_lower_quality else "data_quality = 1"
        con.execute(f"CREATE TEMP VIEW quality_cities AS SELECT * FROM cities WHERE {quality}")
        # Materialize parameterized filters; user-provided strings never become SQL.
        filters, params = [], []
        if country_codes is not None:
            filters.append("country_code IN (SELECT unnest(?))")
            params.append(country_codes)
        if city_names is not None:
            filters.append("city IN (SELECT unnest(?))")
            params.append(city_names)
        where = " AND ".join(filters) or "TRUE"
        con.execute(f"CREATE TEMP TABLE filtered_cities AS SELECT * FROM quality_cities WHERE {where}", params)
        con.execute(f"CREATE TEMP TABLE scope_cities AS SELECT * FROM cities WHERE {where}", params)
        results, coverage = {}, []
        conditions = {
            "q1_student": ("TRUE", "rent_city_centre_share_pct IS NOT NULL AND rent_outside_centre_share_pct IS NOT NULL"),
            "q2_country": ("TRUE", "rent_outside_centre_share_pct IS NOT NULL AND income_annual_wage_usd_ppp > 0"),
            "q3_relocation": ("in_europe_scope", "selected_relocation_share_pct IS NOT NULL"),
            "q4_home_benchmarks": ("country_code = 'AT' AND lower(city) = 'vienna'", "buy_price_sqm_city_centre_usd > 0 OR buy_price_sqm_outside_centre_usd > 0"),
            "q5_family": ("country_code = 'AT' AND lower(city) = 'vienna'", "average_monthly_net_salary_usd > 0 AND selected_family_recurring_usd IS NOT NULL AND (home_85m2_city_centre_usd > 0 OR home_85m2_outside_centre_usd > 0)"),
        }
        for name in QUERIES:
            family = name.startswith(("q4", "q5"))
            selected = "quality_cities" if family else "filtered_cities"
            unfiltered = "cities" if family else "scope_cities"
            con.execute(f"CREATE OR REPLACE TEMP VIEW selected_cities AS SELECT * FROM {selected}")
            results[name] = con.execute((PROJECT_ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")).df()
            scope, valid = conditions[name]
            total = con.execute(f"SELECT count(*) FROM {unfiltered} WHERE {scope}").fetchone()[0]
            quality_rows = con.execute(f"SELECT count(*) FROM {selected} WHERE {scope}").fetchone()[0]
            eligible = con.execute(f"SELECT count(*) FROM {selected} WHERE ({scope}) AND ({valid})").fetchone()[0]
            coverage.append({"question": name, "scope_city_count": total,
                             "excluded_quality": total - quality_rows,
                             "excluded_inputs_or_context": quality_rows - eligible,
                             "eligible_city_count": eligible, "output_rows": len(results[name])})
    return results, pd.DataFrame(coverage)


def export_results(business_dir: Path = PROJECT_ROOT / "data/business", output_dir: Path = PROJECT_ROOT / "data/analytics") -> dict:
    summary = {}
    for mode, lower_quality in [("primary", False), ("sensitivity", True)]:
        results, coverage = analyze(business_dir, include_lower_quality=lower_quality)
        destination = Path(output_dir) / mode
        destination.mkdir(parents=True, exist_ok=True)
        for name, frame in results.items():
            frame.to_csv(destination / f"{name}.csv", index=False)
        coverage.to_csv(destination / "coverage.csv", index=False)
        summary[mode] = {name: len(frame) for name, frame in results.items()}
    (Path(output_dir) / "results_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--business-dir", type=Path, default=PROJECT_ROOT / "data/business")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "data/analytics")
    args = parser.parse_args()
    print(json.dumps(export_results(args.business_dir, args.output_dir), indent=2))


if __name__ == "__main__":
    main()
