import hashlib
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from src.analytics import analyze, export_results
from src.integration import integrate, run_integration
from src.preprocessing import PROJECT_ROOT


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cost, cls.income, cls.properties = [pd.read_parquet(PROJECT_ROOT / "data/cleaned" / f"{name}.parquet")
            for name in ["cost_of_living", "income", "property_prices"]]

    def fixture(self):
        cost = self.cost.loc[(self.cost.country_code == "AT") & (self.cost.city == "Vienna")].copy()
        cost["average_monthly_net_salary_usd"] = 2000.0
        cost["rent_1bed_city_centre_monthly_usd"] = 800.0
        cost["rent_1bed_outside_centre_monthly_usd"] = 600.0
        return cost

    def test_many_to_one_join_and_baseline_overlap(self):
        cities, countries = integrate(self.cost, self.income, self.properties)
        self.assertEqual(len(cities), len(self.cost))
        self.assertFalse(countries.country_code.duplicated().any())
        self.assertEqual(cities.loc[cities.in_all_three, "country_code"].nunique(), 23)

    def test_net_salary_denominator_and_ppp_separation(self):
        cost = self.fixture()
        income = self.income.copy()
        income["annual_wage_usd_ppp"] *= 100
        cities, _ = integrate(cost, income, self.properties)
        self.assertEqual(cities.rent_city_centre_share_pct.iloc[0], 40)
        self.assertEqual(cities.rent_outside_centre_share_pct.iloc[0], 30)

    def test_missing_basket_is_not_zero_and_zero_salary_is_ineligible(self):
        cost = self.fixture()
        cost["milk_1l_usd"] = pd.NA
        cost["average_monthly_net_salary_usd"] = 0
        cities, _ = integrate(cost, self.income, self.properties)
        self.assertTrue(cities.selected_relocation_monthly_usd.isna().all())
        self.assertTrue(cities.rent_outside_centre_share_pct.isna().all())
        self.assertTrue(cities.remaining_after_selected_costs_usd.isna().all())

    def test_zero_transport_is_valid_and_home_price_zero_is_not(self):
        cost = self.fixture()
        cost["monthly_transport_pass_usd"] = 0
        cost["buy_price_sqm_city_centre_usd"] = 0
        cities, _ = integrate(cost, self.income, self.properties)
        self.assertTrue(cities.selected_relocation_monthly_usd.notna().all())
        self.assertTrue(cities.home_85m2_city_centre_usd.isna().all())

    def test_duplicate_country_and_city_keys_fail(self):
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            integrate(self.cost, pd.concat([self.income, self.income.iloc[:1]]), self.properties)
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            integrate(pd.concat([self.cost, self.cost.iloc[:1]]), self.income, self.properties)

    def test_currency_mismatch_fails(self):
        cost = self.fixture()
        cost["monetary_basis"] = "ppp"
        with self.assertRaisesRegex(ValueError, "monetary basis"):
            integrate(cost, self.income, self.properties)

    def test_missing_country_context_keeps_city(self):
        cities, _ = integrate(self.fixture(), self.income[self.income.country_code != "AT"], self.properties)
        self.assertEqual(len(cities), 1)
        self.assertFalse(cities.has_income_context.iloc[0])
        self.assertEqual(cities.rent_outside_centre_share_pct.iloc[0], 30)


class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.business = Path(cls.temp.name) / "business"
        run_integration(output_dir=cls.business)
        cls.results, cls.coverage = analyze(cls.business)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_all_questions_and_coverage(self):
        self.assertTrue(all(not frame.empty for frame in self.results.values()))
        c = self.coverage
        self.assertTrue((c.scope_city_count == c.excluded_quality + c.excluded_inputs_or_context + c.eligible_city_count).all())
        self.assertTrue(self.results["q1_student"].data_quality.eq(1).all())
        self.assertFalse(self.results["q2_country"].country_code.duplicated().any())
        self.assertEqual(len(self.results["q4_home_benchmarks"]), 3)
        self.assertEqual(len(self.results["q5_family"]), 4)

    def test_family_two_earners_halves_multiple(self):
        family = self.results["q5_family"]
        for location in family.location.unique():
            rows = family[family.location == location].set_index("earners")
            self.assertAlmostEqual(rows.loc[1, "price_to_annual_net_income"], 2 * rows.loc[2, "price_to_annual_net_income"])
            self.assertAlmostEqual(rows.loc[1, "selected_family_recurring_usd"], rows.loc[2, "selected_family_recurring_usd"])

    def test_filters_are_safe_and_family_is_independent(self):
        results, _ = analyze(self.business, country_codes=["AT"], city_names=["Vienna"])
        self.assertEqual(results["q3_relocation"].city.tolist(), ["Vienna"])
        results, _ = analyze(self.business, country_codes=["'; DROP TABLE cities; --"])
        self.assertTrue(results["q1_student"].empty)
        self.assertEqual(len(results["q5_family"]), 4)

    def test_sensitivity_increases_coverage(self):
        results, coverage = analyze(self.business, include_lower_quality=True)
        self.assertGreaterEqual(len(results["q3_relocation"]), len(self.results["q3_relocation"]))
        self.assertTrue(coverage.excluded_quality.eq(0).all())

    def test_country_median_uses_one_observation_per_city(self):
        cities = pd.read_parquet(self.business / "city_affordability.parquet")
        selected = cities[cities.data_quality.eq(1) & cities.country_code.eq("AT")]
        expected = selected.rent_outside_centre_share_pct.dropna().median()
        actual = self.results["q2_country"].set_index("country_code").loc["AT", "median_rent_share_pct"]
        self.assertAlmostEqual(actual, expected)

    def test_reproducible_outputs_and_unchanged_inputs(self):
        inputs = list((PROJECT_ROOT / "data/cleaned").glob("*"))
        before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs if p.is_file()}
        first = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.business.iterdir()}
        run_integration(output_dir=self.business)
        second = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in self.business.iterdir()}
        self.assertEqual(first, second)
        after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs if p.is_file()}
        self.assertEqual(before, after)
        export_results(self.business, Path(self.temp.name) / "analytics")
        self.assertTrue((Path(self.temp.name) / "analytics/primary/q3_relocation.csv").exists())


if __name__ == "__main__":
    unittest.main()
