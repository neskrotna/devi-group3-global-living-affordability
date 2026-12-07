# Global Living Affordability

Group project for the **Data Engineering & Visualization** course.

This project explores global living affordability by combining data about cost of living, income, and real estate prices. The goal is to analyze how affordable different locations are for people in different life situations.

---

## Datasets

The project combines three static datasets.

### 1. Global Cost of Living

**Source:** Kaggle - Global Cost of Living  
**URL:** https://www.kaggle.com/datasets/mvieira101/global-cost-of-living

The dataset contains cost-of-living information for cities and countries worldwide, including expenses such as rent, groceries, restaurants, transportation, utilities, and other everyday costs.

**Geographical level:** City / Country

---

### 2. Average Annual Wages

**Source:** OECD - Average Annual Wages  
**URL:** https://www.oecd.org/en/data/indicators/average-annual-wages.html

The dataset contains average annual wage information for different countries. For this project, the 2025 values expressed in constant US dollars and converted using private-consumption purchasing power parities (PPP) are used. These are gross full-time-equivalent wages, not net salaries. They must not be used directly as denominators for nominal USD costs.

**Geographical level:** Country  
**Reference year:** 2025

---

### 3. Global Property Prices

**Source:** Untera - Global Property Price Data  
**URL:** https://github.com/PataMills/global-property-price-data

For this project, we use:

`untera-global-price-per-sqm-2026.csv`

The dataset contains median residential asking prices per square meter across different countries, from the publisher's June 2026 snapshot. These are national listing benchmarks, not city-specific transaction prices.

**Geographical level:** Country  
**Reference year:** 2026

---

## User Stories

### User Story 1: Student

> As a student, I want to compare the cost of living in different cities with the average income in their countries so that I can identify affordable places to live after graduation.

**Datasets used:**
- Global Cost of Living
- Average Annual Wages

---

### User Story 2: Young Professional Relocating Within Europe

> As a young professional planning to relocate within Europe, I want to compare living expenses, average salaries, and property prices across different locations so that I can choose an affordable place to live and potentially buy a home in the future.

**Datasets used:**
- Global Cost of Living
- Average Annual Wages
- Global Property Prices

**Note:** Affordability calculations are based on city-level net salaries and living expenses. National PPP-adjusted wages and property prices are used as additional comparison indicators.

---

### User Story 3: Family Buying a Home

> As a family considering buying a home in Vienna, we want to compare property prices, typical living costs, and local income levels so that we can evaluate the overall affordability of living and owning a home there.

**Datasets used:**
- Global Cost of Living
- Average Annual Wages
- Global Property Prices

---

## Project Structure

```text
devi-group3-global-living-affordability/
├── data/
│   ├── raw/                         # Original CSV files, unchanged
│   │   ├── cost-of-living/
│   │   ├── income/
│   │   └── real-estate/
│   ├── cleaned/                     # Three Parquet tables + quality flags/report
│   ├── business/                    # City facts, country context and build audit
│   └── analytics/                   # Primary and sensitivity query exports
│
├── notebooks/
│   ├── data_exploration.ipynb
│   ├── data_preprocessing.ipynb     # Separate, executed preprocessing notebook
│   └── install_dependencies.ipynb   # Install into the selected notebook kernel
├── app.py                          # Streamlit analytical dashboard
├── sql/                            # Five DuckDB analytical queries
├── src/                            # Preprocessing, integration and analytics
├── tests/                          # Country mapping and preprocessing checks
├── docs/
│   ├── analytical_questions.md
│   └── preprocessing.md
├── db/                             # Existing PostgreSQL setup/playground notebooks
├── install_dependencies.py         # Install requirements using the current Python
├── requirements.txt
├── roadmap.txt
├── README.md
└── .gitignore
```

## Analytical questions and preprocessing

The [five analytical questions](docs/analytical_questions.md) cover the student, European relocation, and Vienna family stories. The [analytics guide](docs/analytics.md) documents the implemented business layer, five DuckDB queries, and Streamlit dashboard. [Executed results](docs/analytical_results.md) include coverage and limitations.

The new [data preprocessing notebook](notebooks/data_preprocessing.ipynb) prepares the selected cost-of-living version 2, OECD wages, and property prices. It is separate from the exploration notebook and includes executed quality checks and Parquet read-back verification. The [preprocessing guide](docs/preprocessing.md) describes the output schemas and handoff to storage/integration.

### Setup and run

Use Python 3.11–3.13. Each teammate can use their own existing Python installation. The installer uses the selected kernel's Python, so no shared environment name or machine-specific path is needed.

1. Open [install_dependencies.ipynb](notebooks/install_dependencies.ipynb), select an available Python kernel, and click **Run All**. It installs `requirements.txt` into that kernel's Python.
2. Open [data_preprocessing.ipynb](notebooks/data_preprocessing.ipynb) and select the **same Python kernel**.
3. **Restart Kernel**, then click **Run All**.

Alternatively, from the repository root in a terminal:

```powershell
python install_dependencies.py
python -m jupyterlab
```

In JupyterLab, open `notebooks/data_preprocessing.ipynb` and click **Run All**.

To generate the same outputs without Jupyter:

```powershell
python -m src.preprocessing
```

The command accepts `--raw-dir` and `--output-dir` for other data-lake locations. It writes `cost_of_living.parquet`, `income.parquet`, `property_prices.parquet`, `quality_flags.parquet`, and `quality_report.json` under `data/cleaned` by default. A rerun replaces these generated files. Original CSVs are preserved.

The supplied data produces 4,956 city rows, 34 country wage rows (excluding the OECD aggregate), and 62 country property rows. There are 23 country codes shared by all three. Missing values and statistical outliers are retained and documented. City cost dates stay unknown; the PPP/nominal distinction and national/city geography must remain explicit in later analyses.

Run the regression checks with:

```powershell
python -m unittest discover -s tests -v
```

These check country aliases and ambiguous Congo records, missing versus zero values, duplicates, invalid numbers, units, Parquet round trips, unchanged raw files, and reproducible exports. The business layer, DuckDB analyses and dashboard are implemented on this branch. Streaming/database integration remains a separate team task.

### Integration, analysis and dashboard (Edy)

After installing the updated `requirements.txt` in the same Python environment:

```powershell
python -m src.integration
python -m src.analytics
python -m streamlit run app.py
```

Integration writes `data/business/`; analytics writes `data/analytics/primary/` and `data/analytics/sensitivity/`. These are reproducible exports and can be rebuilt with the commands above. The dashboard includes country/city filters, quality sensitivity, coverage counts, downloadable tables, and one-/two-earner Vienna scenarios. The data dates and scenario exclusions remain visible.

The executed [analysis notebook](notebooks/affordability_analysis.ipynb) reproduces the analytical workflow. The [analytics guide](docs/analytics.md) contains schemas, basket assumptions, test instructions and the future engineering handoff. This implementation does not modify or complete the PostgreSQL, Docker, streaming or database ingestion tasks assigned to Gabriela.
