-- ======================================================================
-- EKFC Catering Performance and Cost Analytics Platform
-- DuckDB Star Schema DDL (11 Dimensions + 8 Fact Tables, Currency: AED)
-- =====================================================================

-- ---------------------------------------------
-- DIMENSION TABLES (11)
-- --------------------------------------------

CREATE TABLE IF NOT EXISTS dim_date (
    date_id           INTEGER PRIMARY KEY,
    full_date         DATE NOT NULL UNIQUE,
    year              INTEGER NOT NULL,
    quarter           INTEGER NOT NULL,
    month             INTEGER NOT NULL,
    month_name        VARCHAR NOT NULL,
    day_of_month      INTEGER NOT NULL,
    day_of_week       INTEGER NOT NULL,
    day_name          VARCHAR NOT NULL,
    is_weekend        BOOLEAN NOT NULL,
    peak_travel_flag  BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_airline (
    airline_id        VARCHAR PRIMARY KEY,
    airline_code      VARCHAR NOT NULL,
    airline_name      VARCHAR NOT NULL,
    alliance          VARCHAR,
    service_tier      VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_airport (
    airport_id        VARCHAR PRIMARY KEY,
    iata_code         VARCHAR NOT NULL,
    airport_name      VARCHAR NOT NULL,
    city              VARCHAR NOT NULL,
    country           VARCHAR NOT NULL,
    region            VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_route (
    route_id          VARCHAR PRIMARY KEY,
    origin_iata       VARCHAR NOT NULL,
    destination_iata  VARCHAR NOT NULL,
    route_code        VARCHAR NOT NULL,
    haul_type         VARCHAR NOT NULL, -- Short-Haul, Medium-Haul, Long-Haul, Ultra-Long-Haul
    flight_band       VARCHAR NOT NULL, -- Day, Evening, Late-Night
    distance_km       INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_aircraft (
    aircraft_id       VARCHAR PRIMARY KEY,
    aircraft_type     VARCHAR NOT NULL,
    body_type         VARCHAR NOT NULL, -- Wide-Body, Narrow-Body
    seat_capacity     INTEGER NOT NULL,
    galley_zone_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_cabin_class (
    cabin_id          VARCHAR PRIMARY KEY,
    cabin_code        VARCHAR NOT NULL,
    cabin_name        VARCHAR NOT NULL, -- First, Business, Economy
    service_standard  VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_meal_type (
    meal_type_id      VARCHAR PRIMARY KEY,
    meal_code         VARCHAR NOT NULL,
    meal_name         VARCHAR NOT NULL,
    is_special_meal   BOOLEAN NOT NULL,
    dietary_category  VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_menu_item (
    menu_item_id      VARCHAR PRIMARY KEY,
    menu_code         VARCHAR NOT NULL,
    menu_name         VARCHAR NOT NULL,
    cabin_code        VARCHAR NOT NULL,
    meal_code         VARCHAR NOT NULL,
    standard_cost_aed DECIMAL(10, 2) NOT NULL,
    shelf_life_hours  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_supplier (
    supplier_id       VARCHAR PRIMARY KEY,
    supplier_name     VARCHAR NOT NULL,
    supply_category   VARCHAR NOT NULL,
    origin_country    VARCHAR NOT NULL,
    lead_time_days    INTEGER NOT NULL,
    contract_tier     VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_cost_centre (
    cost_centre_id    VARCHAR PRIMARY KEY,
    cost_centre_code  VARCHAR NOT NULL,
    cost_centre_name  VARCHAR NOT NULL,
    department        VARCHAR NOT NULL,
    location_hub      VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_flight (
    flight_id         VARCHAR PRIMARY KEY,
    flight_number     VARCHAR NOT NULL,
    flight_date       DATE NOT NULL,
    airline_id        VARCHAR NOT NULL,
    route_id          VARCHAR NOT NULL,
    aircraft_id       VARCHAR NOT NULL,
    sched_departure   TIMESTAMP NOT NULL,
    actual_departure  TIMESTAMP,
    turnaround_mins   INTEGER NOT NULL,
    flight_status     VARCHAR NOT NULL
);

-- -----------------------------------------
-- FACT TABLES (8)
-- -----------------------------------------

CREATE TABLE IF NOT EXISTS fact_flight (
    flight_fact_id    VARCHAR PRIMARY KEY,
    flight_id         VARCHAR NOT NULL,
    date_id           INTEGER NOT NULL,
    airline_id        VARCHAR NOT NULL,
    route_id          VARCHAR NOT NULL,
    aircraft_id       VARCHAR NOT NULL,
    passenger_count   INTEGER NOT NULL,
    first_pax         INTEGER NOT NULL,
    business_pax      INTEGER NOT NULL,
    economy_pax       INTEGER NOT NULL,
    load_factor_pct   DECIMAL(5, 2) NOT NULL,
    departure_delay_m INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_meal_order (
    meal_order_id     VARCHAR PRIMARY KEY,
    flight_id         VARCHAR NOT NULL,
    date_id           INTEGER NOT NULL,
    airline_id        VARCHAR NOT NULL,
    route_id          VARCHAR NOT NULL,
    cabin_id          VARCHAR NOT NULL,
    meal_type_id      VARCHAR NOT NULL,
    menu_item_id      VARCHAR NOT NULL,
    special_meal_flag BOOLEAN NOT NULL,
    forecast_meals    INTEGER NOT NULL,
    ordered_meals     INTEGER NOT NULL,
    fulfilled_meals   INTEGER NOT NULL,
    last_min_change_m INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_meal_uplift (
    uplift_id         VARCHAR PRIMARY KEY,
    flight_id         VARCHAR NOT NULL,
    date_id           INTEGER NOT NULL,
    cabin_id          VARCHAR NOT NULL,
    meal_type_id      VARCHAR NOT NULL,
    cost_centre_id    VARCHAR NOT NULL,
    planned_meals     INTEGER NOT NULL,
    loaded_meals      INTEGER NOT NULL,
    uplift_timestamp  TIMESTAMP NOT NULL,
    cutoff_minutes    INTEGER NOT NULL,
    on_time_flag      BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_meal_consumption (
    consumption_id    VARCHAR PRIMARY KEY,
    flight_id         VARCHAR NOT NULL,
    date_id           INTEGER NOT NULL,
    cabin_id          VARCHAR NOT NULL,
    meal_type_id      VARCHAR NOT NULL,
    loaded_meals      INTEGER NOT NULL,
    consumed_meals    INTEGER NOT NULL,
    returned_meals    INTEGER NOT NULL,
    discarded_meals   INTEGER NOT NULL,
    recovered_meals   INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_labour (
    labour_id         VARCHAR PRIMARY KEY,
    date_id           INTEGER NOT NULL,
    work_date         DATE NOT NULL,
    cost_centre_id    VARCHAR NOT NULL,
    shift_name        VARCHAR NOT NULL,
    production_area   VARCHAR NOT NULL,
    team_code         VARCHAR NOT NULL,
    planned_hours     DECIMAL(8, 2) NOT NULL,
    actual_hours      DECIMAL(8, 2) NOT NULL,
    overtime_hours    DECIMAL(8, 2) NOT NULL,
    meals_produced    INTEGER NOT NULL,
    labour_cost_aed   DECIMAL(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_cost (
    cost_id           VARCHAR PRIMARY KEY,
    flight_id         VARCHAR,
    production_order  VARCHAR,
    date_id           INTEGER NOT NULL,
    cost_centre_id    VARCHAR NOT NULL,
    airline_id        VARCHAR,
    route_id          VARCHAR,
    cabin_id          VARCHAR,
    cost_category     VARCHAR NOT NULL, -- Food & Ingredients, Labour, Packaging & Equipment, Cold Chain & Logistics, Overhead
    standard_cost_aed DECIMAL(12, 2) NOT NULL,
    actual_cost_aed   DECIMAL(12, 2) NOT NULL,
    currency          VARCHAR NOT NULL DEFAULT 'AED'
);

CREATE TABLE IF NOT EXISTS fact_waste (
    waste_id          VARCHAR PRIMARY KEY,
    flight_id         VARCHAR,
    date_id           INTEGER NOT NULL,
    cost_centre_id    VARCHAR NOT NULL,
    route_id          VARCHAR,
    cabin_id          VARCHAR,
    meal_type_id      VARCHAR,
    menu_item_id      VARCHAR,
    waste_stage       VARCHAR NOT NULL, -- Kitchen Prep, Uplift Excess, Cabin Return, Cold Chain Expiry
    waste_reason      VARCHAR NOT NULL,
    waste_meals       INTEGER NOT NULL,
    waste_weight_kg   DECIMAL(10, 2) NOT NULL,
    waste_cost_aed    DECIMAL(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_supplier (
    supplier_fact_id  VARCHAR PRIMARY KEY,
    purchase_order_id VARCHAR NOT NULL,
    supplier_id       VARCHAR NOT NULL,
    menu_item_id      VARCHAR,
    date_id           INTEGER NOT NULL,
    delivery_date     DATE NOT NULL,
    ingredient_name   VARCHAR NOT NULL,
    ordered_qty_kg    DECIMAL(10, 2) NOT NULL,
    received_qty_kg   DECIMAL(10, 2) NOT NULL,
    rejected_qty_kg   DECIMAL(10, 2) NOT NULL,
    unit_cost_aed     DECIMAL(10, 2) NOT NULL,
    total_cost_aed    DECIMAL(12, 2) NOT NULL,
    on_time_delivery  BOOLEAN NOT NULL
);