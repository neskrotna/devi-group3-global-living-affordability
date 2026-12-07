WITH summary AS (
    SELECT country_code, country, count(*) AS eligible_city_count,
           median(rent_outside_centre_share_pct) AS median_rent_share_pct,
           quantile_cont(rent_outside_centre_share_pct, 0.25) AS p25_rent_share_pct,
           quantile_cont(rent_outside_centre_share_pct, 0.75) AS p75_rent_share_pct
    FROM selected_cities
    WHERE rent_outside_centre_share_pct IS NOT NULL
    GROUP BY country_code, country
)
SELECT s.*, c.income_annual_wage_usd_ppp, c.income_reference_year,
       c.income_wage_basis, s.eligible_city_count < 3 AS sparse_city_sample
FROM summary s JOIN countries c USING (country_code)
WHERE c.income_annual_wage_usd_ppp > 0
ORDER BY median_rent_share_pct, country_code;
