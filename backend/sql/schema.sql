-- Marketing Intelligence platform. Money: spend in INR lakh, premium/commission in INR.
-- data_class is one of 'synthetic', 'public', 'internal' so real and generated data never mix silently.
DROP SCHEMA IF EXISTS mi CASCADE;
DROP SCHEMA IF EXISTS synthetic_truth CASCADE;
CREATE SCHEMA mi;
CREATE SCHEMA synthetic_truth;

CREATE TABLE mi.dim_region  (region_id text PRIMARY KEY, name text NOT NULL);
CREATE TABLE mi.dim_channel (channel_id text PRIMARY KEY, name text NOT NULL);
CREATE TABLE mi.dim_product (
  product_id text PRIMARY KEY, name text NOT NULL, segment text, status text NOT NULL
    CHECK (status IN ('existing','new','discontinued')),
  note text);
CREATE TABLE mi.dim_campaign (
  campaign_id text PRIMARY KEY,
  channel_id text NOT NULL REFERENCES mi.dim_channel,
  product_id text NOT NULL REFERENCES mi.dim_product,
  quarter text NOT NULL);

CREATE TABLE mi.fact_marketing_weekly (
  week_start date NOT NULL,
  region_id text NOT NULL REFERENCES mi.dim_region,
  campaign_id text NOT NULL REFERENCES mi.dim_campaign,
  channel_id text NOT NULL REFERENCES mi.dim_channel,
  product_id text NOT NULL REFERENCES mi.dim_product,
  spend_lakh double precision NOT NULL CHECK (spend_lakh >= 0),
  impressions bigint, clicks bigint, reach bigint,
  leads integer, applications integer,
  attributed_policies integer,  -- platform attribution; NOT incremental
  data_class text NOT NULL DEFAULT 'synthetic',
  PRIMARY KEY (week_start, region_id, campaign_id));

CREATE TABLE mi.fact_sales_weekly (
  week_start date NOT NULL,
  region_id text NOT NULL REFERENCES mi.dim_region,
  product_id text NOT NULL REFERENCES mi.dim_product,
  policies_issued integer NOT NULL CHECK (policies_issued >= 0),
  premium double precision NOT NULL,     -- excludes GST
  commission double precision NOT NULL,  -- sales-linked; not advertising spend
  avg_premium double precision NOT NULL,
  data_class text NOT NULL DEFAULT 'synthetic',
  PRIMARY KEY (week_start, region_id, product_id));

CREATE TABLE mi.fact_external_weekly (
  week_start date NOT NULL,
  region_id text NOT NULL REFERENCES mi.dim_region,
  tax_season int, fy_end int, festival int, gst_exempt int,
  price_index double precision, competitor_index double precision, competitor_campaign int,
  search_interest double precision, medical_inflation_pct double precision,
  data_class text NOT NULL DEFAULT 'synthetic',
  PRIMARY KEY (week_start, region_id));

CREATE TABLE mi.competitor_fact (
  id serial PRIMARY KEY, insurer text NOT NULL, product text, topic text NOT NULL,
  detail text NOT NULL, source_url text, accessed date, verification text NOT NULL,
  data_class text NOT NULL DEFAULT 'public');

CREATE TABLE mi.social_post (
  id serial PRIMARY KEY, posted date NOT NULL, region_id text REFERENCES mi.dim_region,
  source text NOT NULL, insurer text NOT NULL, body text NOT NULL,
  data_class text NOT NULL DEFAULT 'synthetic');

CREATE TABLE mi.keyword_interest (
  week_start date NOT NULL, keyword text NOT NULL, interest double precision NOT NULL,
  data_class text NOT NULL DEFAULT 'synthetic', PRIMARY KEY (week_start, keyword));

CREATE TABLE mi.model_run (
  run_id serial PRIMARY KEY, created_at timestamptz NOT NULL DEFAULT now(),
  curves jsonb NOT NULL, curve_samples jsonb NOT NULL, report jsonb NOT NULL);

CREATE TABLE mi.fact_contribution (
  run_id int NOT NULL REFERENCES mi.model_run ON DELETE CASCADE,
  week_start date NOT NULL, region_id text NOT NULL, channel_id text NOT NULL,
  product_id text NOT NULL, campaign_id text NOT NULL,
  incremental_policies double precision NOT NULL);
CREATE INDEX ON mi.fact_contribution (run_id, week_start);

CREATE TABLE mi.fact_decomposition (
  run_id int NOT NULL REFERENCES mi.model_run ON DELETE CASCADE,
  week_start date NOT NULL, region_id text NOT NULL, component text NOT NULL,
  policies double precision NOT NULL);
CREATE INDEX ON mi.fact_decomposition (run_id, week_start);

CREATE TABLE synthetic_truth.channel_effect (
  week_start date NOT NULL, region_id text NOT NULL, channel_id text NOT NULL,
  incremental_policies double precision NOT NULL);
