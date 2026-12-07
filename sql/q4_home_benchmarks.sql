WITH vienna AS (
    SELECT * FROM selected_cities WHERE country_code = 'AT' AND lower(city) = 'vienna'
), benchmarks AS (
    SELECT 'Vienna centre' AS benchmark, buy_price_sqm_city_centre_usd AS usd_per_sqm,
           reference_year, source_file, NULL::BIGINT AS listings_sampled
    FROM vienna
    UNION ALL
    SELECT 'Vienna outside centre', buy_price_sqm_outside_centre_usd,
           reference_year, source_file, NULL::BIGINT FROM vienna
    UNION ALL
    SELECT 'Austria national asking-price benchmark', property_usd_per_sqm,
           property_reference_year, property_source_file, property_listings_sampled
    FROM countries WHERE country_code = 'AT'
)
SELECT b.*, 85 * b.usd_per_sqm AS home_85m2_usd,
       b.usd_per_sqm - c.property_usd_per_sqm AS difference_from_national_usd_per_sqm
FROM benchmarks b LEFT JOIN countries c ON c.country_code = 'AT'
WHERE b.usd_per_sqm > 0
ORDER BY benchmark;
