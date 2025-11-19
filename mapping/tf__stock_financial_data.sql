{{
  config(
    materialized = "table_function",
    alias='stock_financial_data',
    function_arguments='run_date DATE'
  )
}}

-- Table function that standardizes quarterly financials and enriches them
-- with exchange, outstanding shares, industries, and listing date.
-- Input cutoff is controlled by the run_date argument.

with

-- Build end-of-month snapshots (by YYYY-MM period) of exchange and shares
stock_infos_by_period as (
    select distinct
        format_date('%Y-%m', date) as period,
        sec_cd,

        array_agg(exchange.exchange order by date desc)[offset(0)] as exchange, -- latest exchange in month
        array_agg(issued_shares.outstanding_shares order by date desc)[offset(0)] as outstanding_shares -- latest shares in month
    from
        {{ ref('stock_exchange_by_trading_dates') }} exchange
    left join
        {{ ref('stock_issued_shares_by_trading_dates') }} issued_shares
        using (date, sec_cd)
    group by 1, 2
),

-- Enrich with industries and listed_date at end-of-month grain
eom_values as (
    select distinct
        stock_infos_by_period.*,

        industry.industry_lv1_vn as industry_lv1, -- Vietnamese industry names
        industry.industry_lv2_vn as industry_lv2,
        industry.industry_lv3_vn as industry_lv3,
        industry.industry_lv4_vn as industry_lv4,

        listing.listed_date -- first issued/listed date from VSD infos
    from
        stock_infos_by_period
    left join
        {{ ref('stock_industry_mapping_stg') }} industry
        using (sec_cd)
    left join
        {{ ref('stock_listing_infos_from_infos_table_stg') }} listing
        using (sec_cd)
),

-- Map company_form (BANK, NON_FINANCE, SECURITIES, INSURANCE) per ticker
form as (
    select distinct
        sec_cd,
        company_form
    from
        {{ source('market_data_raw', 'financial_item_codes_vnd') }},
        unnest(split(code_list, ',')) as sec_cd
),

-- Select harmonized quarterly metrics from the pivoted wide table
stock_financial_quarterly as (
    select distinct
        fiscal_date,
        sfq.sec_cd,
        # balance sheet
        bs_12700 as total_asset, -- Total assets
        bs_14000 - bs_14240 as owner_equity, -- Equity net of treasury stock
        case
            when form.company_form != 'BANK' then bs_13000 -- Total liabilities (non-banks)
            else 0
        end as liabilities,
        bs_13100 as current_liabilities, -- Short-term liabilities
        bs_13300 as longterm_liabilities, -- Long-term liabilities
        bs_11000 as current_asset, -- Current assets
        bs_12000 as long_term_asset, -- Non-current assets
        case
            when form.company_form = 'BANK' then bs_412000 -- Loans to customers (banks)
            else 0
        end as customer_loans,
        case
            when form.company_form = 'BANK' then bs_413300 -- Customer deposits (banks)
            else 0
        end as customer_deposit,
        bs_14310 as bonus_welfare, -- Bonus & welfare fund
        bs_700036 as bonus_welfare_before_2010, -- Historical bonus/welfare balance
        bs_14140 as treasury_stock, -- Treasury shares
        # income statement
        case
            when form.company_form in ('NON_FINANCE', 'SECURITIES', 'INSURANCE') then pnl_21001 -- Net sales / operating revenue
            when form.company_form = 'BANK' then pnl_421100 + pnl_421200 # interest income + service income
        end as net_sales,
        case
            when form.company_form in ('NON_FINANCE', 'SECURITIES', 'INSURANCE') then pnl_23100 -- Gross profit (non-banks)
            # (interest income - interest expense) + (service income - service expense)
            when form.company_form = 'BANK' then (pnl_421100 - pnl_422100) + (pnl_421200 - pnl_422200)
        end as gross_profit,
        case
            when form.company_form in ('NON_FINANCE', 'SECURITIES') then pnl_23110 -- Operating profit (non-financial/securities)
            when form.company_form = 'INSURANCE' then pnl_23800 -- Operating profit per insurance mapping
            when form.company_form = 'BANK' then pnl_88888 -- Bank-specific operating profit
        end as net_profit_from_operating,
        pnl_23000 as net_profit_after_tax, -- Profit after tax (NPAT)
        pnl_700074 as common_net_income, -- Net income attributable to equity holders
        pnl_23500 as minor_benefit, -- Minority interest
        # cash flow
        cf_32000 as net_operating_cashflow, -- Net cash from operating activities
        -- dividend (cash outflows, recorded as negative)
        0 - (cf_600142 + cf_33600) as dividend,

        # stock infos
        eom_values.exchange,
        eom_values.listed_date,
        eom_values.outstanding_shares,
        eom_values.industry_lv1,
        eom_values.industry_lv2,
        eom_values.industry_lv3,
        eom_values.industry_lv4,

        form.company_form
    from
        {{ ref('stock_financial_quarterly') }} sfq
    left join
        form using (sec_cd)
    left join
        eom_values
        on (format_date('%Y-%m', sfq.fiscal_date) = eom_values.period and sfq.sec_cd = eom_values.sec_cd)
    where date(fiscal_date) <= date(run_date) -- respect cutoff
)

select * from stock_financial_quarterly
