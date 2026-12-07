SELECT country_code, country, city, data_quality, outlier_count, reference_year,
       rent_city_centre_share_pct, rent_outside_centre_share_pct,
       average_monthly_net_salary_usd, income_annual_wage_usd_ppp, income_reference_year,
       has_income_context
FROM selected_cities
WHERE rent_city_centre_share_pct IS NOT NULL AND rent_outside_centre_share_pct IS NOT NULL
ORDER BY rent_outside_centre_share_pct, country_code, city;
