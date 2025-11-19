# Stock Financials Lineage → fundamental_features_stock

This document summarizes the lineage from the vendor financials into `fundamental_features_stock`, and provides ready-to-run BigQuery queries to explore each table/function.

## Lineage Map

market_data_lake.stock_financial_vnd → stock_financial_stg → stock_financial_quarterly → tf__stock_financial_data(run_date) → fundamental_features_stock

## Upstream Context

- Source assembled in lake: `kf-data-prod.market_data_lake.stock_financial_vnd` is created by uniting six raw VND tables (BS/PNL/CF; annual + quarter) in: `orchestrator/market_dagster_dbt_module/market_python_module/assets/table_lake_from_raw.py` (search for `stock_financial_vnd`).

## Mapping Tables

The following mapping tables are used to standardize and interpret raw financial item codes:

- **`bctc_mapping`**: Maps raw BCTC (Báo cáo tài chính) item codes to standardized financial statement line items across Balance Sheet (BS), Income Statement (IS/PNL), and Cash Flow (CF) statements.
- **`cf_mapping`**: Specialized mapping table for Cash Flow statement items, mapping vendor-specific CF codes to standardized cash flow categories (operating, investing, financing activities).
- **`is_mapping`**: Income Statement (IS) mapping table that translates raw P&L/income statement codes to standardized revenue, expense, and profit line items.

These mappings ensure consistent financial data interpretation across different report formats and company types (NON_FINANCE, BANK, SECURITIES, INSURANCE).

## Stage 1: stock_financial_stg

- File: `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/staging/stock_financial_stg.sql`
- Source: `{{ source('market_data_lake', 'stock_financial_vnd') }}`
- Uses mapping tables:
  - **`bctc_mapping`**: Primary mapping for all financial statement items
  - **`cf_mapping`**: Specific Cash Flow statement mappings
  - **`is_mapping`**: Income Statement line item mappings
- Derives `item_code_str` via macro `stringify_financial_item_cd_vnd` mapping `model_type` to prefixes `bs_`, `pnl_`, `cf_`.
- Filters to true quarter-ends: 03-31, 06-30, 09-30, 12-31.
- Keeps tidy columns: `sec_cd, fiscal_date, numeric_value, item_code_str, report_type`.

## Stage 2: stock_financial_quarterly

- File: `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/warehouse/stock_financial_quarterly.sql`
- Pivots `item_code_str` to wide columns with `sum(numeric_value)` per `(sec_cd, fiscal_date)` using `dbt_utils.pivot`.
- Filters `report_type = 'QUARTER'`.

## Stage 3: Table Function tf__stock_financial_data

- File: `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/warehouse/tf__stock_financial_data.sql`
- Materialized as table function `stock_financial_data(run_date DATE)`.
- Enriches with monthly end-of-month snapshots:
  - `stock_exchange_by_trading_dates` → exchange by date.
  - `stock_issued_shares_by_trading_dates` → outstanding shares by date.
  - `stock_industry_mapping_stg` → industry lv1–lv4 names.
  - `stock_listing_infos_from_infos_table_stg` → `listed_date`.
- Maps company form from `market_data_raw.financial_item_codes_vnd` (expands `code_list` to `sec_cd`) to choose form-aware metrics.
- Harmonizes key fields, examples:
  - Balance sheet: `total_asset = bs_12700`, `owner_equity = bs_14000 - bs_14240`, `liabilities = bs_13000` (0 for BANK), `current_liabilities = bs_13100`, `current_asset = bs_11000`, `long_term_asset = bs_12000`, `treasury_stock = bs_14140`.
  - Bank specifics: `customer_loans = bs_412000`, `customer_deposit = bs_413300` for BANK.
  - P&L (form-aware):
    - `net_sales`: NON_FINANCE/SECURITIES/INSURANCE → `pnl_21001`; BANK → `pnl_421100 + pnl_421200`.
    - `gross_profit`: NON_FINANCE/SECURITIES/INSURANCE → `pnl_23100`; BANK → `(pnl_421100 - pnl_422100) + (pnl_421200 - pnl_422200)`.
    - `net_profit_after_tax = pnl_23000`, `common_net_income = pnl_700074`.
  - Cash flow: `net_operating_cashflow = cf_32000`.
  - Dividend cash out: `dividend = -(cf_600142 + cf_33600)`.
- Filters to `fiscal_date <= run_date`.

## Stage 4: fundamental_features_stock

- File: `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/warehouse/fundamental_features_stock.sql`
- Calls table function at “now”: `from {{ ref('tf__stock_financial_data') }}(current_date)`.
- Computes TTM aggregates (last 4 quarters per `sec_cd`): `net_profit_ttm`, `gross_profit_ttm`, `net_sales_ttm`, `cfo_ttm`, `dividend_ttm`, and averages: `owner_equity_avg`, `total_asset_avg`, `liabilities_avg`.
- Derives ratios: `current_ratio`, `roe`, `roa`, `net_profit_margin`, `debt_over_equity`, `gross_margin_ratio`, `eps`, `asset_turnover`, quality (`diff_profit_cfo`), and growths (`net_sales_ttm_growth`, `net_sales_yoy_growth`, `net_profit_ttm_growth`, `net_profit_margin_growth`).
- Adds a 9-signal Piotroski-style `fscore` using quarter-over-quarter improvements and guards for negative equity.

## Key File References

- `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/staging/stock_financial_stg.sql:1`
- `orchestrator/market_dagster_dbt_module/market_dbt_module/macros/stringify_financial_item_cd_vnd.sql:1`
- `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/warehouse/stock_financial_quarterly.sql:1`
- `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/warehouse/tf__stock_financial_data.sql:1`
- `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/warehouse/stock_exchange_by_trading_dates.sql:1`
- `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/warehouse/stock_issued_shares_by_trading_dates.sql:1`
- `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/staging/stock_industry_mapping_stg.sql:1`
- `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/staging/stock_listing_infos_from_infos_table_stg.sql:1`
- `orchestrator/market_dagster_dbt_module/market_dbt_module/models/market/warehouse/fundamental_features_stock.sql:1`

---

# Exploration Queries (BigQuery)

Replace the `sec_cd` filter as needed (e.g., `'HPG'`). Adjust project/dataset if they differ in your environment.

## Lake source: stock_financial_vnd

```sql
-- Preview latest rows
SELECT *
FROM kf-data-prod.market_data_lake.stock_financial_vnd
ORDER BY fiscal_date DESC
LIMIT 100;

-- Focus on one ticker
SELECT *
FROM kf-data-prod.market_data_lake.stock_financial_vnd
WHERE sec_cd = 'HPG'
ORDER BY fiscal_date DESC
LIMIT 200;

-- Quick profiling
SELECT report_type, model_type, COUNT(*) AS rows
FROM kf-data-prod.market_data_lake.stock_financial_vnd
GROUP BY 1, 2
ORDER BY 1, 2;
```

## Staging: stock_financial_stg

```sql
-- Sample rows (item_code_str available)
SELECT sec_cd, fiscal_date, item_code_str, numeric_value, report_type
FROM kf-data-prod.market_data_stg.stock_financial_stg
ORDER BY fiscal_date DESC
LIMIT 200;

-- One ticker
SELECT *
FROM kf-data-prod.market_data_stg.stock_financial_stg
WHERE sec_cd = 'HPG'
ORDER BY fiscal_date DESC
LIMIT 200;

-- Explore available item_code_str values
SELECT DISTINCT item_code_str
FROM kf-data-prod.market_data_stg.stock_financial_stg
ORDER BY 1;
```

## Quarterly pivot: stock_financial_quarterly

```sql
-- Quick look at core columns
SELECT
  sec_cd,
  fiscal_date,
  bs_12700 AS total_asset,
  bs_14000,
  bs_14240,
  pnl_21001 AS net_sales,
  pnl_23000 AS net_profit,
  cf_32000 AS cfo
FROM kf-data-prod.market_data_warehouse.stock_financial_quarterly
ORDER BY fiscal_date DESC
LIMIT 100;

-- One ticker across quarters
SELECT *
FROM kf-data-prod.market_data_warehouse.stock_financial_quarterly
WHERE sec_cd = 'HPG'
ORDER BY fiscal_date DESC;

-- See all pivoted columns
SELECT column_name, data_type
FROM kf-data-prod.market_data_warehouse.INFORMATION_SCHEMA.COLUMNS
WHERE table_name = 'stock_financial_quarterly'
ORDER BY ordinal_position;
```

## Table function: stock_financial_data(run_date DATE)

```sql
-- Call with current date
SELECT *
FROM kf-data-prod.market_data_warehouse.stock_financial_data(CURRENT_DATE())
WHERE sec_cd = 'HPG'
ORDER BY fiscal_date DESC;

-- Narrow to core fields at a fixed run date
SELECT
  fiscal_date,
  sec_cd,
  total_asset,
  owner_equity,
  liabilities,
  net_sales,
  gross_profit,
  net_profit_after_tax,
  net_operating_cashflow,
  dividend,
  outstanding_shares,
  exchange,
  industry_lv1
FROM kf-data-prod.market_data_warehouse.stock_financial_data(DATE '2024-12-31')
WHERE sec_cd = 'HPG'
ORDER BY fiscal_date DESC;
```

## Final features: fundamental_features_stock

```sql
-- Latest rows for a ticker
SELECT *
FROM kf-data-prod.market_data_warehouse.fundamental_features_stock
WHERE sec_cd = 'HPG'
ORDER BY fiscal_date DESC
LIMIT 100;

-- Most recent quarter per ticker
SELECT * EXCEPT(rn)
FROM (
  SELECT t.*, ROW_NUMBER() OVER (PARTITION BY sec_cd ORDER BY fiscal_date DESC) rn
  FROM kf-data-prod.market_data_warehouse.fundamental_features_stock t
)
WHERE rn = 1;

-- Columns overview
SELECT column_name, data_type
FROM kf-data-prod.market_data_warehouse.INFORMATION_SCHEMA.COLUMNS
WHERE table_name = 'fundamental_features_stock'
ORDER BY ordinal_position;
```

## Notes

- Project is `kf-data-prod` in the repo code; adjust if your GCP project differs.
- `stock_financial_stg` dataset name may vary by your dbt target; update the dataset if needed.

