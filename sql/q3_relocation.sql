SELECT country_code, country, city, data_quality, outlier_count, reference_year,
       average_monthly_net_salary_usd, selected_groceries_monthly_usd,
       selected_relocation_monthly_usd, selected_relocation_share_pct,
       remaining_after_selected_costs_usd,
       income_annual_wage_usd_ppp, income_reference_year,
       property_usd_per_sqm, property_reference_year, property_listings_sampled,
       has_income_context, has_property_context
FROM selected_cities
WHERE in_europe_scope AND selected_relocation_share_pct IS NOT NULL
ORDER BY remaining_after_selected_costs_usd DESC, country_code, city;
