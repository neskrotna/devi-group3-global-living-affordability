# Analytical results — supplied snapshots

Generated from the business Parquet data with `src.analytics.analyze`, primary quality mode (`data_quality = 1`). Reproduce with the [analysis notebook](../notebooks/affordability_analysis.ipynb) or commands in [analytics.md](analytics.md). These are descriptive results from mismatched source snapshots, not current prices or household recommendations.

## Coverage

| question | scope_city_count | excluded_quality | excluded_inputs_or_context | eligible_city_count | output_rows |
| --- | --- | --- | --- | --- | --- |
| q1_student | 4956 | 4033 | 1 | 922 | 922 |
| q2_country | 4956 | 4033 | 372 | 551 | 34 |
| q3_relocation | 1852 | 1420 | 2 | 430 | 430 |
| q4_home_benchmarks | 1 | 0 | 0 | 1 | 3 |
| q5_family | 1 | 0 | 0 | 1 | 4 |

The sensitivity view (including lower/unknown-quality rows) has 3,005 paired rent comparisons and 1,056 relocation comparisons. The primary view has 922 and 430 respectively. This substantial difference should accompany comparisons and rankings. Q2 summarizes 34 countries before the minimum-city filter; country counts are not city counts. Q4 has three price benchmarks; Q5 has four scenarios.

## 1. Student rent burden

In the primary paired-rent sample, **Dunedin, New Zealand** has the lowest reported outside-centre rent share: **6.04%** of average city net salary (centre: **12.79%**). This is a sample ranking, not a recommendation. Review quality flags, salary representativeness and unknown observation dates before interpreting any extreme value.

| city | country | rent_outside_centre_share_pct | rent_city_centre_share_pct | outlier_count |
| --- | --- | --- | --- | --- |
| Dunedin | New Zealand | 6.04 | 12.79 | 1 |
| `Ajman | United Arab Emirates | 8.67 | 14.91 | 1 |
| Bhopal | India | 10.18 | 15.37 | 0 |
| Hsinchu | Taiwan | 10.49 | 15.06 | 1 |
| Thiruvananthapuram | India | 11.73 | 15.83 | 0 |

## 2. Country wages and rent burdens

Restricting to at least three eligible cities leaves **30 countries**. The Spearman descriptive rank association between national annual gross PPP wages and country median city rent share is **-0.568** (calculated as Pearson correlation of average ranks, one observation per country). This is not a nominal-cost/PPP-income ratio. It is not causal, population weighted, or adjusted for snapshot dates and city selection. The dashboard exposes the minimum-city threshold and quartiles for sensitivity review.

| country | eligible_city_count | median_rent_share_pct | p25_rent_share_pct | p75_rent_share_pct |
| --- | --- | --- | --- | --- |
| South Korea | 3 | 17.07 | 15.1 | 18.9 |
| Japan | 7 | 18.28 | 17.49 | 21.16 |
| Denmark | 5 | 19.39 | 18.88 | 23.01 |
| Switzerland | 11 | 20.53 | 18.03 | 24.66 |
| Germany | 40 | 23.53 | 17.71 | 26.46 |
| Finland | 6 | 23.64 | 21.77 | 27.87 |
| Norway | 7 | 23.79 | 19.67 | 25.36 |
| France | 14 | 24.08 | 22.03 | 26.86 |

## 3. Selected monthly relocation costs

**Zug, Switzerland** has the largest remaining income in the primary European-scope sample under the fixed one-adult scenario: **USD 5,790.91/month** after **USD 2,144.47** of selected expenses. That figure excludes many costs and uses a reported average salary. Its national property benchmark is missing; country context availability must be checked before interpreting this as a complete three-source comparison.

| city | country | selected_relocation_monthly_usd | remaining_after_selected_costs_usd | has_income_context | has_property_context |
| --- | --- | --- | --- | --- | --- |
| Zug | Switzerland | 2144.47 | 5790.91 | True | False |
| Zurich | Switzerland | 2215.38 | 4567.61 | True | False |
| Bern | Switzerland | 1547.86 | 4542.31 | True | False |
| Basel | Switzerland | 1823.9 | 4392.83 | True | False |
| Winterthur | Switzerland | 1749.48 | 4305.07 | True | False |

## 4. Vienna home-price benchmarks

| benchmark | usd_per_sqm | home_85m2_usd | reference_year | listings_sampled |
| --- | --- | --- | --- | --- |
| Austria national asking-price benchmark | 5133.0 | 436305.0 | 2026 | 15706 |
| Vienna centre | 9318.15 | 792042.75 | unknown | unknown |
| Vienna outside centre | 5843.77 | 496720.45 | unknown | unknown |

The Austrian national asking-price benchmark is supplied by **Untera**, June 2026; city prices have unknown dates. The estimated 85 m² prices are size scenarios. Differences are not current Vienna premiums, price growth or observed median home prices.

## 5. Vienna one-/two-earner scenarios

Centre purchase-price-to-annual-net-income multiples are **24.13** for one earner and **12.06** for two. Outside-centre multiples are **15.13** and **7.57**. These are ratios, not years required to save.

The selected utilities/internet/two-transit-pass subtotal is **USD 320.24/month**. It excludes food, childcare, housing finance, maintenance, taxes and other spending. The one-/two-earner difference follows the assumption of two identical average salaries, not observed household data.

## Scope and reproducibility

The build preserves 4,956 city rows and verifies 23 countries in all three sources. Country context remains separate from city net-income ratios. Source hashes, exact schemas and assumptions are saved in `data/business/integration_report.json`; detailed quality flags are retained. The test suite checks join cardinality, missing values, zeros, currency basis, country aggregation, household scenarios, quality sensitivity and dashboard interactions.

Gabriela's database and streaming components are outside this analytical run. Complete end-to-end team validation, final presentation and submission remain pending.
