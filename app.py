"""Local dashboard. Run: python -m streamlit run app.py."""
from pathlib import Path

import pandas as pd
import streamlit as st

from src.analytics import analyze
from src.integration import GROCERY_BASKET

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Global Living Affordability", page_icon="🌍", layout="wide")
st.title("Global Living Affordability")
st.caption("Group 3 · City costs, national context, and transparent household scenarios")
st.info("Historical snapshots: city cost dates are unknown; OECD wages are 2025 gross PPP USD; national property asking prices are from June 2026. These are descriptive comparisons, not current quotes.")
business = ROOT / "data/business"
if not all((business / name).exists() for name in ["city_affordability.parquet", "country_context.parquet"]):
    st.warning("Prepare the business data first: run `python -m src.integration` from the repository root.")
    st.stop()


@st.cache_data
def load_cities(path: str, modified_ns: int) -> pd.DataFrame:
    return pd.read_parquet(path)


city_path = business / "city_affordability.parquet"
cities = load_cities(str(city_path), city_path.stat().st_mtime_ns)
lower_quality = st.sidebar.checkbox("Include lower/unknown-quality rows", value=False)
st.sidebar.caption("Primary view uses data_quality = 1. Sensitivity view includes all quality levels; missing metric inputs remain excluded.")
country_map = dict(zip(cities.country_code, cities.country))
country_codes = st.sidebar.multiselect("Countries (student and relocation views)", sorted(country_map), format_func=lambda code: country_map[code])
available = cities if not country_codes else cities[cities.country_code.isin(country_codes)]
city_names = st.sidebar.multiselect("Cities (student and relocation views)", sorted(available.city.unique()))
results, coverage = analyze(business, include_lower_quality=lower_quality,
                            country_codes=country_codes or None, city_names=city_names or None)
st.sidebar.caption("Vienna family scenarios always use Vienna/Austria, independently of these filters.")


def table(frame: pd.DataFrame, key: str) -> None:
    if frame.empty:
        st.warning("No eligible observations for this selection. Try broader filters or inspect coverage below.")
    else:
        st.dataframe(frame, hide_index=True)
        st.download_button("Download this table (CSV)", frame.to_csv(index=False).encode("utf-8"), f"{key}.csv", "text/csv", key=key)


overview, student, relocation, family, sources = st.tabs([
    "Global Overview", "Student Affordability", "Young Professional Relocation",
    "Family and Home Ownership", "Data Sources and Limitations",
])
with overview:
    st.subheader("Coverage before conclusions")
    columns = st.columns(3)
    columns[0].metric("Cities in business dataset", len(cities))
    columns[1].metric("Countries in all three sources", cities.loc[cities.in_all_three, "country_code"].nunique())
    columns[2].metric("Eligible European relocation cities", len(results["q3_relocation"]))
    st.caption("The first two figures describe the whole dataset; the relocation count respects the filters.")
    table(coverage, "coverage")
    st.caption("Counts refer to cities. Q4 output also contains a separate national benchmark; Q5 can produce four household scenarios per eligible Vienna row. Output rows therefore differ from eligible city counts.")
with student:
    st.subheader("Q1 · How much of a city’s average net salary goes to rent?")
    st.caption("Both one-bedroom rents and a positive city net salary are required for a paired comparison. National gross PPP wages are separate context, not the denominator.")
    rents = results["q1_student"]
    if not rents.empty:
        chart = rents.head(15).copy()
        chart["place"] = chart.city + ", " + chart.country_code
        st.bar_chart(chart.set_index("place")[["rent_city_centre_share_pct", "rent_outside_centre_share_pct"]], horizontal=True)
    table(rents, "q1_student")
    st.subheader("Q2 · National wages and sampled city rent burdens")
    minimum = st.slider("Minimum eligible cities per country", 1, 20, 3)
    country = results["q2_country"]
    country = country[country.eligible_city_count >= minimum]
    st.caption("One observation per country; medians and quartiles are unweighted across eligible cities. Country/city filters also affect this sample. Default minimum: three cities.")
    if not country.empty:
        st.scatter_chart(country, x="income_annual_wage_usd_ppp", y="median_rent_share_pct", size="eligible_city_count", color="country")
    table(country, "q2_country")
with relocation:
    st.subheader("Q3 · Comparing selected monthly relocation costs in Europe")
    st.caption("One adult: outside-centre one-bedroom rent + one transit pass + utilities quoted for 85 m² + internet + a fixed selected grocery basket. Utility figures are not rescaled to a one-bedroom apartment. Amounts are nominal USD per month.")
    with st.expander("Basket quantities and exclusions"):
        st.json(GROCERY_BASKET)
        st.write("Illustrative quantities, not a nutritional or complete household budget. Excludes insurance, healthcare, moving costs, deposits, clothing, leisure, and unlisted food. A positive remainder does not establish affordability. National property prices and PPP wages are contextual indicators.")
    moves = results["q3_relocation"]
    if not moves.empty:
        chart = moves.head(15).copy()
        chart["place"] = chart.city + ", " + chart.country_code
        st.bar_chart(chart.set_index("place")[["selected_relocation_monthly_usd", "remaining_after_selected_costs_usd"]], horizontal=True)
    table(moves, "q3_relocation")
with family:
    st.subheader("Q4 · An illustrative 85 m² home: Vienna and Austria")
    st.caption("City and national benchmarks differ in date, geography, and sampling. Differences do not measure price growth or a current Vienna premium. National listing data: Untera.")
    table(results["q4_home_benchmarks"], "q4_home_benchmarks")
    st.subheader("Q5 · One versus two earners in Vienna")
    st.caption("Each earner is assumed to receive the reported city average net salary. Selected recurring costs include utilities, internet, and two adult transit passes.")
    table(results["q5_family"], "q5_family")
    st.warning("Income remaining is before housing finance and other spending. Food, childcare, maintenance, taxes, fees, deposits and mortgage payments are excluded. Price-to-income multiples are not years needed to save or lending recommendations.")
with sources:
    st.markdown("""
    - **City costs:** [Global Cost of Living, Kaggle](https://www.kaggle.com/datasets/mvieira101/global-cost-of-living), version 2. Nominal USD; observation year unknown.
    - **Country wages:** [OECD Average Annual Wages](https://www.oecd.org/en/data/indicators/average-annual-wages.html), 2025, gross full-time-equivalent, constant 2025 USD PPP.
    - **Country property:** [Untera / Global Property Price Data](https://github.com/PataMills/global-property-price-data), June 2026 national median asking-price USD/m² benchmarks.

    Country context is joined once per country. Do not average repeated national wage values over city rows. Missing values are never zero-filled; denominators must be positive. Outliers are retained with review counts. Dates are not harmonized and no population weighting is available. See `docs/analytics.md` for exact schemas, European scope and reproduction commands.
    """)
