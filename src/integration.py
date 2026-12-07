"""Build reproducible city facts and country context: python -m src.integration."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from .preprocessing import PROJECT_ROOT

# An explicit analytical scope, including transcontinental countries. No inferred
# continent labels: see docs/analytics.md for the complete inclusion policy.
EUROPE_CODES = frozenset("AL AD AT BY BE BA BG HR CY CZ DK EE FI FR DE GR HU IS IE IT XK LV LI LT LU MT MD MC ME NL MK NO PL PT RO RU SM RS SK SI ES SE CH TR UA GB VA".split())
GROCERY_BASKET = {
    "milk_1l_usd": 8, "white_bread_500g_usd": 8, "rice_1kg_usd": 2,
    "eggs_12_usd": 2, "chicken_fillets_1kg_usd": 4, "apples_1kg_usd": 4,
    "potato_1kg_usd": 4,
}
RELOCATION_COMPONENTS = [
    "rent_1bed_outside_centre_monthly_usd", "monthly_transport_pass_usd",
    "utilities_85m2_monthly_usd", "internet_monthly_usd", *GROCERY_BASKET,
]
FAMILY_COMPONENTS = ["utilities_85m2_monthly_usd", "internet_monthly_usd", "monthly_transport_pass_usd"]


def _key(frame: pd.DataFrame, keys: list[str], name: str) -> None:
    if frame[keys].isna().any().any():
        raise ValueError(f"{name}: null key")
    normalized = frame[keys].astype("string").apply(lambda c: c.str.strip().str.casefold())
    if normalized.eq("").any().any() or normalized.duplicated().any():
        raise ValueError(f"{name}: empty or duplicate key {keys}")


def _basis(frame: pd.DataFrame, expected: str, name: str) -> None:
    if not frame.currency.eq("USD").fillna(False).all() or not frame.monetary_basis.eq(expected).fillna(False).all():
        raise ValueError(f"{name}: unexpected currency or monetary basis")


def _ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return numerator.div(denominator.where(denominator.gt(0)))


def integrate(cost: pd.DataFrame, income: pd.DataFrame, properties: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Retain all cities; country measurements are context, never denominators."""
    cost = cost.copy()
    for frame, keys, name in [(cost, ["country_code", "city"], "cost"),
                              (income, ["country_code"], "income"),
                              (properties, ["country_code"], "property")]:
        _key(frame, keys, name)
    _basis(cost, "nominal_usd", "cost")
    _basis(income, "constant_2025_usd_ppp_private_consumption", "income")
    _basis(properties, "nominal_usd", "property")
    # Validate selected measures even when this API receives data outside the CLI.
    measures = set(RELOCATION_COMPONENTS + ["average_monthly_net_salary_usd",
        "rent_1bed_city_centre_monthly_usd", "buy_price_sqm_city_centre_usd",
        "buy_price_sqm_outside_centre_usd"])
    for column in measures:
        cost[column] = pd.to_numeric(cost[column], errors="raise").astype("Float64")
        observed = cost[column].dropna()
        if ((observed < 0) | ~np.isfinite(observed)).any():
            raise ValueError(f"cost: invalid measure {column}; run preprocessing")
    wage = income.rename(columns={c: f"income_{c}" for c in income if c != "country_code"})
    prop = properties.rename(columns={c: f"property_{c}" for c in properties if c != "country_code"})
    countries = wage.merge(prop, on="country_code", how="outer", validate="one_to_one")
    countries = countries.sort_values("country_code").reset_index(drop=True)
    city = cost.merge(countries, on="country_code", how="left", validate="many_to_one")
    city["has_income_context"] = city.income_source_file.notna()
    city["has_property_context"] = city.property_source_file.notna()
    city["in_all_three"] = city.has_income_context & city.has_property_context
    city["in_europe_scope"] = city.country_code.isin(EUROPE_CODES)
    salary = city.average_monthly_net_salary_usd
    for location in ["city_centre", "outside_centre"]:
        city[f"rent_{location}_share_pct"] = 100 * _ratio(city[f"rent_1bed_{location}_monthly_usd"], salary)
    groceries = city[list(GROCERY_BASKET)].mul(pd.Series(GROCERY_BASKET))
    city["selected_groceries_monthly_usd"] = groceries.sum(axis=1, min_count=len(GROCERY_BASKET))
    city["relocation_missing_inputs"] = city[RELOCATION_COMPONENTS].isna().sum(axis=1)
    city["selected_relocation_monthly_usd"] = (
        city.rent_1bed_outside_centre_monthly_usd + city.monthly_transport_pass_usd
        + city.utilities_85m2_monthly_usd + city.internet_monthly_usd + city.selected_groceries_monthly_usd
    )
    city["selected_relocation_share_pct"] = 100 * _ratio(city.selected_relocation_monthly_usd, salary)
    city["remaining_after_selected_costs_usd"] = (salary - city.selected_relocation_monthly_usd).where(salary.gt(0))
    city["selected_family_recurring_usd"] = city.utilities_85m2_monthly_usd + city.internet_monthly_usd + 2 * city.monthly_transport_pass_usd
    # Price zero is retained from cleaning but is not eligible as a home-price estimate.
    for location in ["city_centre", "outside_centre"]:
        price = city[f"buy_price_sqm_{location}_usd"]
        city[f"home_85m2_{location}_usd"] = 85 * price.where(price.gt(0))
    return city.sort_values(["country_code", "city"]).reset_index(drop=True), countries


def run_integration(cleaned_dir: Path = PROJECT_ROOT / "data/cleaned", output_dir: Path = PROJECT_ROOT / "data/business") -> dict:
    cleaned_dir, output_dir = Path(cleaned_dir), Path(output_dir)
    names = ["cost_of_living", "income", "property_prices"]
    frames = {name: pd.read_parquet(cleaned_dir / f"{name}.parquet") for name in names}
    cities, countries = integrate(*(frames[name] for name in names))
    common = sorted(set.intersection(*(set(f.country_code) for f in frames.values())))
    report = {
        "schema_version": 1,
        "city_rows": len(cities), "country_context_rows": len(countries),
        "countries_in_all_three": common, "countries_in_all_three_count": len(common),
        "baseline_common_country_count": 23, "baseline_overlap_matches": len(common) == 23,
        "cities_without_income_context": int((~cities.has_income_context).sum()),
        "cities_without_property_context": int((~cities.has_property_context).sum()),
        "complete_relocation_baskets": int(cities.selected_relocation_monthly_usd.notna().sum()),
        "source_sha256": {f"{n}.parquet": hashlib.sha256((cleaned_dir / f"{n}.parquet").read_bytes()).hexdigest() for n in names},
        "scenario": {"home_area_m2": 85, "groceries_monthly_quantities": GROCERY_BASKET,
                     "europe_country_codes": sorted(EUROPE_CODES)},
        "schemas": {"city_affordability": {c: str(t) for c, t in cities.dtypes.items()},
                    "country_context": {c: str(t) for c, t in countries.dtypes.items()}},
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    cities.to_parquet(output_dir / "city_affordability.parquet", index=False)
    countries.to_parquet(output_dir / "country_context.parquet", index=False)
    shutil.copyfile(cleaned_dir / "quality_flags.parquet", output_dir / "quality_flags.parquet")
    report["source_sha256"]["quality_flags.parquet"] = hashlib.sha256((cleaned_dir / "quality_flags.parquet").read_bytes()).hexdigest()
    (output_dir / "integration_report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cleaned-dir", type=Path, default=PROJECT_ROOT / "data/cleaned")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "data/business")
    args = parser.parse_args()
    result = run_integration(args.cleaned_dir, args.output_dir)
    print(f"{result['city_rows']} cities; {result['countries_in_all_three_count']} common countries")


if __name__ == "__main__":
    main()
