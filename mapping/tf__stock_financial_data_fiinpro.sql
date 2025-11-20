{{
  config(
    materialized = "table_function",
    alias='stock_financial_data_fiinpro',
    function_arguments='run_date DATE'
  )
}}

-- Table function that standardizes quarterly financials using FiinPro mapping codes
-- Updated mappings based on manual verification (see matching-issues.md)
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
        {{ source('market_data_raw', 'financial_item_codes_fiinpro') }},
        unnest(split(code_list, ',')) as sec_cd
),

-- Select harmonized quarterly metrics from the pivoted wide table (FiinPro source)
stock_financial_quarterly as (
    select distinct
        fiscal_date,
        sfq.sec_cd,
        
        # balance sheet (FiinPro uses BS codes)
        BS_12700 as total_asset, -- Total assets (BCTC mapping verified)
        BS_14000 - BS_14240 as owner_equity, -- Equity net of treasury stock
        case
            when form.company_form != 'BANK' then BS_13000 -- Total liabilities (non-banks)
            else 0
        end as liabilities,
        BS_13100 as current_liabilities, -- Short-term liabilities
        BS_13300 as longterm_liabilities, -- Long-term liabilities
        BS_11000 as current_asset, -- Current assets
        BS_12000 as long_term_asset, -- Non-current assets
        case
            when form.company_form = 'BANK' then BS_412000 -- Loans to customers (banks)
            else 0
        end as customer_loans,
        case
            when form.company_form = 'BANK' then BS_413300 -- Customer deposits (banks)
            else 0
        end as customer_deposit,
        BS_14310 as bonus_welfare, -- Bonus & welfare fund
        BS_700036 as bonus_welfare_before_2010, -- Historical bonus/welfare balance
        BS_14140 as treasury_stock, -- Treasury shares
        
        # income statement (FiinPro uses IS codes)
        case
            when form.company_form in ('NON_FINANCE', 'SECURITIES', 'INSURANCE') then IS_21001 -- Net sales / operating revenue
            when form.company_form = 'BANK' then IS_421100 + IS_421200 -- Interest income + service income
        end as net_sales,
        
        case
            when form.company_form in ('NON_FINANCE', 'SECURITIES', 'INSURANCE') then IS_23100 -- Gross profit (non-banks)
            -- (interest income - interest expense) + (service income - service expense)
            when form.company_form = 'BANK' then (IS_421100 - IS_422100) + (IS_421200 - IS_422200)
        end as gross_profit,
        
        -- Operating profit: company_form-specific mappings
        -- NON_FINANCE: IS "Lãi/lỗ từ hoạt động kinh doanh"
        -- SECURITIES: IS "KẾT QUẢ HOẠT ĐỘNG"
        -- INSURANCE: IS 12 "Lợi nhuận thuần hoạt động kinh doanh bảo hiểm"
        -- BANK: IS 40 "LN thuần từ hoạt động kinh doanh trước CF dự phòng rủi ro tín dụng"
        case
            when form.company_form in ('NON_FINANCE', 'SECURITIES') then IS_23110 -- Operating profit
            when form.company_form = 'INSURANCE' then IS_23800 -- IS 12
            when form.company_form = 'BANK' then IS_88888 -- IS 40
        end as net_profit_from_operating,
        
        IS_23000 as net_profit_after_tax, -- IS 21: Profit after tax (NPAT)
        
        -- Common net income: company_form-specific
        -- SECURITIES: IS 152
        case
            when form.company_form = 'SECURITIES' then IS_700074 -- IS 152
            else IS_700074 -- Net income attributable to equity holders (default)
        end as common_net_income,
        
        IS_23500 as minor_benefit, -- Minority interest
        
        # cash flow (FiinPro uses CF codes)
        CF_32000 as net_operating_cashflow, -- Net cash from operating activities
        
        -- Dividend: CF36 maps to BOTH CF_600142 AND CF_33600
        -- Both are summed together for total dividend cash outflow
        -- CF_600142: "Tiền trả cổ tức" (Cash dividends paid)
        -- CF_33600: Additional dividend-related payment
        0 - (CF_600142 + CF_33600) as dividend,
        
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
        {{ ref('stock_financial_quarterly_fiinpro') }} sfq
    left join
        form using (sec_cd)
    left join
        eom_values
        on (format_date('%Y-%m', sfq.fiscal_date) = eom_values.period and sfq.sec_cd = eom_values.sec_cd)
    where date(fiscal_date) <= date(run_date) -- respect cutoff
)

select * from stock_financial_quarterly
