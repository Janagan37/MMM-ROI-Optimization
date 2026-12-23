-- Renewal data and the churn results. Replaces only these two tables.
CREATE SCHEMA IF NOT EXISTS mi;
DROP TABLE IF EXISTS mi.policy_renewal, mi.churn_report;
CREATE TABLE mi.policy_renewal (
  policy_id text PRIMARY KEY, product_id text NOT NULL, region_id text NOT NULL,
  age integer NOT NULL, tenure_years integer NOT NULL, premium double precision NOT NULL,
  premium_change_pct double precision NOT NULL,
  claim text NOT NULL CHECK (claim IN ('none', 'paid', 'partly paid', 'rejected')),
  complaint boolean NOT NULL, sales_channel text NOT NULL, instalment boolean NOT NULL,
  contacted boolean NOT NULL, renewed boolean NOT NULL,
  data_class text NOT NULL DEFAULT 'synthetic');
CREATE TABLE mi.churn_report (created_at timestamptz NOT NULL DEFAULT now(), report jsonb NOT NULL);
