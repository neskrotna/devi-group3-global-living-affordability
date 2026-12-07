WITH scenarios AS (
    SELECT c.*, e.earners, l.location,
           CASE WHEN l.location = 'centre' THEN home_85m2_city_centre_usd
                ELSE home_85m2_outside_centre_usd END AS home_price_usd
    FROM selected_cities c
    CROSS JOIN (VALUES (1), (2)) e(earners)
    CROSS JOIN (VALUES ('centre'), ('outside centre')) l(location)
    WHERE country_code = 'AT' AND lower(city) = 'vienna'
)
SELECT city, earners, location, data_quality, outlier_count, reference_year,
       home_price_usd, earners * average_monthly_net_salary_usd AS household_net_monthly_usd,
       home_price_usd / (12 * earners * average_monthly_net_salary_usd) AS price_to_annual_net_income,
       selected_family_recurring_usd,
       100 * selected_family_recurring_usd / (earners * average_monthly_net_salary_usd) AS selected_recurring_share_pct,
       earners * average_monthly_net_salary_usd - selected_family_recurring_usd AS remaining_before_housing_and_other_costs_usd,
       income_annual_wage_usd_ppp, income_reference_year, property_usd_per_sqm, property_reference_year
FROM scenarios
WHERE average_monthly_net_salary_usd > 0 AND home_price_usd > 0
      AND selected_family_recurring_usd IS NOT NULL
ORDER BY earners, location;
