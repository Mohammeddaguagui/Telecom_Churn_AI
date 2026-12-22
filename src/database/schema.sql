-- Tables du projet uniquement. Les versions antérieures des offres restent lisibles.
CREATE SCHEMA IF NOT EXISTS telecom;

CREATE TABLE IF NOT EXISTS telecom.customers (
    customer_id text PRIMARY KEY CHECK (customer_id ~ '^C[0-9]{5}$')
);

CREATE TABLE IF NOT EXISTS telecom.history (
    customer_id text NOT NULL REFERENCES telecom.customers(customer_id),
    month_end date NOT NULL,
    internet_gb double precision NOT NULL CHECK (internet_gb BETWEEN 0 AND 500),
    call_minutes integer NOT NULL CHECK (call_minutes BETWEEN 0 AND 3000),
    monthly_fee_mad numeric(8,2) NOT NULL CHECK (monthly_fee_mad BETWEEN 50 AND 1000),
    tenure_months integer NOT NULL CHECK (tenure_months BETWEEN 1 AND 240),
    complaints integer NOT NULL CHECK (complaints BETWEEN 0 AND 10),
    technical_incidents integer NOT NULL CHECK (technical_incidents BETWEEN 0 AND 10),
    payment_delay_days integer NOT NULL CHECK (payment_delay_days BETWEEN 0 AND 31),
    outstanding_mad numeric(8,2) NOT NULL CHECK (outstanding_mad BETWEEN 0 AND monthly_fee_mad),
    recent_promotion integer NOT NULL CHECK (recent_promotion IN (0, 1)),
    contract_type text NOT NULL CHECK (contract_type IN ('monthly','annual','two_year')),
    PRIMARY KEY (customer_id, month_end)
);

CREATE TABLE IF NOT EXISTS telecom.offers (
    policy_version text NOT NULL,
    offer_id text NOT NULL,
    priority integer NOT NULL,
    definition jsonb NOT NULL,
    PRIMARY KEY (policy_version, offer_id),
    UNIQUE (policy_version, priority)
);

-- Conserver aussi les demandes portant sur un identifiant client absent.
CREATE TABLE IF NOT EXISTS telecom.decisions (
    request_id uuid PRIMARY KEY,
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    customer_id text NOT NULL CHECK (customer_id ~ '^C[0-9]{5}$'),
    reference_date date NOT NULL,
    model_version text NOT NULL,
    policy_version text NOT NULL,
    score double precision CHECK (score BETWEEN 0 AND 1),
    threshold double precision NOT NULL CHECK (threshold BETWEEN 0 AND 1),
    base_value double precision CHECK (base_value BETWEEN 0 AND 1),
    factors jsonb NOT NULL,
    evaluated_rules jsonb NOT NULL,
    offer_id text,
    action text NOT NULL CHECK (action IN ('recommend_offer','monitor','human_review','customer_not_found')),
    reason text NOT NULL,
    justification text NOT NULL,
    FOREIGN KEY (policy_version, offer_id) REFERENCES telecom.offers(policy_version, offer_id),
    CHECK ((action = 'recommend_offer') = (offer_id IS NOT NULL)),
    CHECK (offer_id IS NULL OR (score IS NOT NULL AND score >= threshold))
);
CREATE INDEX IF NOT EXISTS decisions_customer_time
    ON telecom.decisions (customer_id, recorded_at DESC);
CREATE INDEX IF NOT EXISTS decisions_time ON telecom.decisions (recorded_at DESC);
