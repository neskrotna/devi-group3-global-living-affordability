# Edy's integration, analytics and dashboard

## Run from the repository root

Use the existing project Python 3.11–3.13 environment. Install the updated dependencies into the same interpreter used below.

```powershell
python -m pip install -r requirements.txt
python -m src.preprocessing
python -m src.integration
python -m src.analytics
python -m unittest discover -s tests -v
python -m streamlit run app.py
```

The preprocessing step can be skipped when the supplied cleaned outputs are present. Integration and analytics replace their own generated files on rerun; they never modify the cleaned inputs or raw files. The commands accept `--cleaned-dir`, `--business-dir`, and `--output-dir` as appropriate (`--help` lists them). The dashboard reads `data/business` beside `app.py` and reports the preparation command if files are missing. Rebuild integration after changing cleaned inputs; the dashboard then reloads the updated Parquet data.

Open `notebooks/affordability_analysis.ipynb` with the same Python kernel and Run All to reproduce integration, all five queries, coverage tables and analytical findings. It documents Edy's batch analysis, not a completed streaming/database pipeline.

## Data contract and layers

| File | Grain / key | Purpose |
| --- | --- | --- |
| `data/business/city_affordability.parquet` | One row per `(country_code, city)` | All cleaned city fields, joined country context, eligibility flags and derived metrics |
| `data/business/country_context.parquet` | One row per `country_code` | Outer union of national wage and property records; prevents country summaries from weighting wages by city counts |
| `data/business/quality_flags.parquet` | Original dataset/source row/column/issue | Unmodified preprocessing audit flags |
| `data/business/integration_report.json` | One build | Source hashes, exact output schemas, row counts, overlap check and scenario assumptions |
| `data/analytics/{primary,sensitivity}/q*.csv` | Query-specific | All five results in both quality modes |
| `data/analytics/{primary,sensitivity}/coverage.csv` | One row per question | City scope, quality/input exclusions, eligible cities and output rows |

City source fields retain their existing names, including `reference_year` (unknown), `source_file`, `source_row_number`, `currency`, `monetary_basis`, `data_quality`, and review counts. Every national field except the join key is prefixed `income_` or `property_`; their source rows, dates, currency basis, listing counts and review flags remain separate. Use the `dataset` and source-row fields to connect detailed quality flags back to their records. CSV result tables retain relevant dates and quality indicators; the full provenance is in the business tables and manifest.

Country keys must be nonempty and unique in each reference table. City keys must be nonempty and unique after case normalization. Invalid keys or unexpected currency bases stop the build. Many-to-one left joins preserve all 4,956 cities, including cities lacking national context. A national property observation repeated across city facts must never be treated as an independent city property observation. The supplied snapshot has 23 common countries; the report records both the observed count and whether it matches this baseline, rather than silently dropping new countries.

## Metrics and assumptions

- Rent share: `100 * one_bedroom_monthly_rent / city_monthly_net_salary`. Q1 requires both rents to enable paired comparison. Q2 uses every eligible outside-centre rent share, then calculates one unweighted median and quartiles per country before joining the national wage.
- Selected relocation expenses: outside-centre one-bedroom rent + one monthly transit pass + utilities quoted for 85 m² + internet + the grocery subtotal below. Utilities are taken as quoted, with no unsupported scaling to a one-bedroom apartment. Remaining income equals city net salary minus these selected expenses.
- Selected grocery scenario per month: 8 litres milk, 8 × 500 g white bread, 2 kg rice, 2 dozen eggs, 4 kg chicken fillets, 4 kg apples and 4 kg potatoes. Quantities are illustrative comparison assumptions, not a nutritionally complete diet. They are defined centrally in `src/integration.py`, recorded in the manifest, and shown in the dashboard. Change that definition and rebuild to analyze a different basket.
- Home scenario: 85 m² multiplied by city centre/outside-centre USD/m² or the separate national asking-price benchmark. Home prices must be positive.
- Family scenario: one or two earners, each receiving the reported Vienna average net salary. Price-to-income multiple is home price divided by `12 * earners * salary`. Selected recurring costs are utilities + internet + two transit passes. Remaining income is before housing finance and other costs.

Null inputs propagate to null metrics. A partially observed basket never becomes a cheaper basket. Valid zero-cost services are retained; income denominators must be positive. Statistical outliers remain flagged for review rather than automatically removed.

Primary results require `data_quality = 1`. Sensitivity results include 0 and unknown quality. Q3 additionally uses this explicit Europe comparison scope:

`AL AD AT BY BE BA BG HR CY CZ DK EE FI FR DE GR HU IS IE IT XK LV LI LT LU MT MD MC ME NL MK NO PL PT RO RU SM RS SK SI ES SE CH TR UA GB VA`

This is a disclosed project selection, not a claim that the source has a continent field. It includes Russia, Turkey and Cyprus and includes every sampled city in selected countries, including cities in their Asian territory. It excludes other countries; narrow the dashboard filters when comparing a smaller destination set. `XK` follows the existing user-assigned Kosovo code. Availability of national context is displayed, not required for city-only metrics. Use `has_income_context` and `has_property_context` to identify a complete three-source comparison.

Q2 defaults to at least three eligible cities per country in the dashboard; exports contain all country rows and a `sparse_city_sample` flag. Counts and quartiles must accompany the country median. Q4/Q5 always evaluate Vienna independently of dashboard country/city filters. Coverage counts describe cities, while Q4 also includes a national benchmark and Q5 expands a city into four household scenarios.

## Interpretation limits

OECD wages are 2025 gross full-time-equivalent constant USD PPP, used only as country context. Nominal costs are never divided by PPP wages. City salaries are average net amounts, not graduate salaries or household observations. City observation dates are unknown; Untera's national listing benchmark is June 2026. Comparing these snapshots does not establish current affordability, price growth or causality.

The relocation basket excludes unlisted groceries, moving costs, deposits, insurance, health care, clothing and leisure. Family recurring costs also exclude food, childcare, maintenance, taxes, purchase fees, down payment and mortgage payments. Purchase multiples are not years needed to save. National asking prices are not city transaction prices. These illustrative calculations cannot establish a full household budget or lending decision.

Sources and attribution remain in `docs/analytical_questions.md` and the dashboard. Credit Untera for national property benchmarks.

## Validation and handoff

`tests/test_analytics.py` checks duplicate prevention, currency compatibility, null/zero handling, net/PPP separation, lossless city joins, independent country aggregation, household scenarios, quality modes, filter safety, deterministic exports and unchanged inputs. `tests/test_dashboard.py` exercises initial rendering, country/city filters, sensitivity mode, empty results and missing-data instructions through Streamlit AppTest.

The existing preprocessing tests remain part of the same suite. Generated outputs can be reproduced without PostgreSQL or Spark. Gabriela's database, Docker, streaming, checkpointing and ingestion implementation is outside this change. A future handoff must provide the documented cleaned schemas and unique keys; the complete streaming-to-dashboard integration and team acceptance remain pending.
