
BEGIN;

-- 1. Country reference table

CREATE TABLE IF NOT EXISTS countries (
    country_code TEXT PRIMARY KEY,
    country_name TEXT NOT NULL,

    CHECK (country_code ~ '^[A-Z]{2}$'),
    CHECK (TRIM(country_name) <> '')
);


-- 2. Cost of Living

CREATE TABLE IF NOT EXISTS cost_of_living (

    -- Geographical information
    city TEXT NOT NULL,
    country TEXT NOT NULL,

    -- Restaurants
    meal_inexpensive_restaurant_usd DOUBLE PRECISION,
    meal_for_two_midrange_usd DOUBLE PRECISION,
    mcmeal_usd DOUBLE PRECISION,
    domestic_beer_restaurant_usd DOUBLE PRECISION,
    imported_beer_restaurant_usd DOUBLE PRECISION,
    cappuccino_usd DOUBLE PRECISION,
    coke_pepsi_usd DOUBLE PRECISION,
    water_small_restaurant_usd DOUBLE PRECISION,

    -- Groceries
    milk_1l_usd DOUBLE PRECISION,
    white_bread_500g_usd DOUBLE PRECISION,
    rice_1kg_usd DOUBLE PRECISION,
    eggs_12_usd DOUBLE PRECISION,
    local_cheese_1kg_usd DOUBLE PRECISION,
    chicken_fillets_1kg_usd DOUBLE PRECISION,
    beef_1kg_usd DOUBLE PRECISION,
    apples_1kg_usd DOUBLE PRECISION,
    banana_1kg_usd DOUBLE PRECISION,
    oranges_1kg_usd DOUBLE PRECISION,
    tomato_1kg_usd DOUBLE PRECISION,
    potato_1kg_usd DOUBLE PRECISION,
    onion_1kg_usd DOUBLE PRECISION,
    lettuce_usd DOUBLE PRECISION,
    water_1_5l_usd DOUBLE PRECISION,
    wine_midrange_usd DOUBLE PRECISION,
    domestic_beer_market_usd DOUBLE PRECISION,
    imported_beer_market_usd DOUBLE PRECISION,
    cigarettes_20_pack_usd DOUBLE PRECISION,

    -- Transportation
    one_way_transport_ticket_usd DOUBLE PRECISION,
    monthly_transport_pass_usd DOUBLE PRECISION,
    taxi_start_usd DOUBLE PRECISION,
    taxi_1km_usd DOUBLE PRECISION,
    taxi_1hour_waiting_usd DOUBLE PRECISION,
    gasoline_1l_usd DOUBLE PRECISION,
    volkswagen_golf_usd DOUBLE PRECISION,
    toyota_corolla_usd DOUBLE PRECISION,

    -- Utilities and communication
    utilities_85m2_monthly_usd DOUBLE PRECISION,
    mobile_tariff_1min_usd DOUBLE PRECISION,
    internet_monthly_usd DOUBLE PRECISION,

    -- Sports and leisure
    fitness_monthly_usd DOUBLE PRECISION,
    tennis_court_1hour_usd DOUBLE PRECISION,
    cinema_ticket_usd DOUBLE PRECISION,

    -- Education and childcare
    private_preschool_monthly_usd DOUBLE PRECISION,
    international_primary_school_yearly_usd DOUBLE PRECISION,

    -- Clothing
    jeans_usd DOUBLE PRECISION,
    summer_dress_usd DOUBLE PRECISION,
    nike_running_shoes_usd DOUBLE PRECISION,
    mens_business_shoes_usd DOUBLE PRECISION,

    -- Rental prices
    rent_1bed_city_centre_monthly_usd DOUBLE PRECISION,
    rent_1bed_outside_centre_monthly_usd DOUBLE PRECISION,
    rent_3bed_city_centre_monthly_usd DOUBLE PRECISION,
    rent_3bed_outside_centre_monthly_usd DOUBLE PRECISION,

    -- Property purchase prices
    buy_price_sqm_city_centre_usd DOUBLE PRECISION,
    buy_price_sqm_outside_centre_usd DOUBLE PRECISION,

    -- Salary and financing
    average_monthly_net_salary_usd DOUBLE PRECISION,
    mortgage_interest_rate_percent DOUBLE PRECISION,

    -- Data quality and provenance
    data_quality BIGINT,
    source_row_number BIGINT NOT NULL,
    source_country TEXT,
    country_code TEXT NOT NULL,
    country_code_status TEXT,
    reference_year BIGINT,
    currency TEXT,
    monetary_basis TEXT,
    outlier_count BIGINT,
    zero_value_count BIGINT,
    missing_measure_count BIGINT,
    has_usable_measures BOOLEAN,
    source_file TEXT NOT NULL,

    -- Constraints
    PRIMARY KEY (country_code, city),

    FOREIGN KEY (country_code)
        REFERENCES countries(country_code),

    CHECK (TRIM(city) <> ''),
    CHECK (data_quality IN (0, 1)),
    CHECK (outlier_count >= 0),
    CHECK (zero_value_count >= 0),
    CHECK (missing_measure_count >= 0),
    CHECK (average_monthly_net_salary_usd >= 0)
);

-- 3. Income

CREATE TABLE IF NOT EXISTS income (

    country TEXT NOT NULL,
    annual_wage_usd_ppp DOUBLE PRECISION,
    source_row_number BIGINT NOT NULL,
    source_country TEXT,
    country_code TEXT PRIMARY KEY,
    country_code_status TEXT,
    monthly_wage_usd_ppp DOUBLE PRECISION,
    reference_year BIGINT,
    currency TEXT,
    monetary_basis TEXT,
    wage_basis TEXT,
    outlier_count BIGINT,
    zero_value_count BIGINT,
    missing_measure_count BIGINT,
    has_usable_measures BOOLEAN,
    source_file TEXT NOT NULL,

    FOREIGN KEY (country_code)
        REFERENCES countries(country_code),

    CHECK (annual_wage_usd_ppp > 0),
    CHECK (monthly_wage_usd_ppp > 0),
    CHECK (outlier_count >= 0),
    CHECK (zero_value_count >= 0),
    CHECK (missing_measure_count >= 0)
);

-- 4. Property Prices


CREATE TABLE IF NOT EXISTS property_prices (

    rank BIGINT,
    country_code TEXT PRIMARY KEY,
    country TEXT NOT NULL,
    usd_per_sqm DOUBLE PRECISION,
    listings_sampled BIGINT,
    source_row_number BIGINT NOT NULL,
    source_country TEXT,
    country_code_status TEXT,
    reference_year BIGINT,
    currency TEXT,
    monetary_basis TEXT,
    price_basis TEXT,
    outlier_count BIGINT,
    zero_value_count BIGINT,
    missing_measure_count BIGINT,
    has_usable_measures BOOLEAN,
    source_file TEXT NOT NULL,

    FOREIGN KEY (country_code)
        REFERENCES countries(country_code),

    CHECK (rank > 0),
    CHECK (usd_per_sqm > 0),
    CHECK (listings_sampled > 0),
    CHECK (outlier_count >= 0),
    CHECK (zero_value_count >= 0),
    CHECK (missing_measure_count >= 0)
);

-- 5. Additional indexes


CREATE INDEX IF NOT EXISTS idx_cost_of_living_city
    ON cost_of_living (city);

CREATE INDEX IF NOT EXISTS idx_cost_of_living_quality
    ON cost_of_living (data_quality);

-- Prevent case-insensitive duplicate city records
CREATE UNIQUE INDEX IF NOT EXISTS idx_cost_city_normalized
    ON cost_of_living (country_code, LOWER(TRIM(city)));

COMMIT;