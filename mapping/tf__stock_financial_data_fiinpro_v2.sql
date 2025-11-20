{{
    config(
        materialized='table_function',
        alias='stock_financial_data_fiinpro',
        function_arguments='run_date DATE'
    )
}}

/*
FiinPro Financial Data Transformation
Uses metric_code from exact matches (BS64, IS3, CF36, etc.) instead of item_code
Data comes from different indicator columns based on company_form:
- indicator_Company for NON_FINANCE
- indicator_Bank for BANK
- indicator_Securities for SECURITIES
- indicator_Insurance for INSURANCE
*/

with company_forms as (
    select distinct
        sec_cd,
        company_form
    from {{ ref('company_profiles') }}
),

-- FiinPro data uses metric_code columns based on company_form
stock_financial_quarterly as (
    select distinct
        fiscal_date,
        sfq.sec_cd,
        
        -- Balance Sheet (using metric_code from all_exact_matches.csv)
        -- BS64 (indicator_Company): TỔNG CỘNG TÀI SẢN -> maps to item_code 12700
        BS64 as total_asset,
        
        -- BS95 (indicator_Company): VỐN CHỦ SỞ HỮU -> maps to item_code 14000
        -- BS112 (indicator_Company): Lợi ích cổ đông không kiểm soát -> maps to item_code 14240
        BS95 - COALESCE(BS112, 0) as owner_equity,
        
        -- Liabilities calculation
        case
            when form.company_form != 'BANK' then 
                -- BS65 (indicator_Company): NỢ PHẢI TRẢ -> maps to item_code 13000
                BS65
            else 0
        end as liabilities,
        
        -- BS66 (indicator_Company): Nợ ngắn hạn -> maps to item_code 13100
        BS66 as current_liabilities,
        
        -- BS81 (indicator_Company): Nợ dài hạn -> maps to item_code 13300
        BS81 as longterm_liabilities,
        
        -- BS1 (indicator_Company): TÀI SẢN NGẮN HẠN -> maps to item_code 11000
        BS1 as current_asset,
        
        -- BS27 (indicator_Company): TÀI SẢN DÀI HẠN -> maps to item_code 12000
        BS27 as long_term_asset,
        
        -- Bank-specific: BS158/BS159 (indicator_Bank): Cho vay khách hàng -> maps to item_code 412000
        case
            when form.company_form = 'BANK' then COALESCE(BS158, BS159, 0)
            else null
        end as customer_loans,
        
        -- Bank-specific: BS178 (indicator_Bank): Tiền gửi của khách hàng -> maps to item_code 413300
        case
            when form.company_form = 'BANK' then BS178
            else null
        end as customer_deposit,

        -- Income Statement (using metric_code from all_exact_matches.csv)
        -- IS3 (indicator_Company): Doanh thu thuần -> maps to item_code 21001
        IS3 as net_sales,
        
        -- IS5 (indicator_Securities): LỢI NHUẬN GỘP -> maps to item_code 23100
        -- For banks, calculate from interest income/expense
        case
            when form.company_form != 'BANK' then IS5
            -- Bank gross profit = (Interest Income - Interest Expense) + (Fee Income - Fee Expense)
            -- Need to find correct metric_codes for bank interest/fee items
            else 0  -- TODO: Add bank-specific calculation with correct metric_codes
        end as gross_profit,

        -- Operating profit varies by company_form - need metric_codes from exact matches
        -- From matching-issues.md:
        -- NON_FINANCE/SECURITIES: IS12 "Lãi/(lỗ) từ hoạt động kinh doanh"
        -- INSURANCE: IS12 "Lợi nhuận thuần hoạt động kinh doanh bảo hiểm"  
        -- BANK: IS40 "LN thuần từ hoạt động kinh doanh trước CF dự phòng rủi ro tín dụng"
        case
            when form.company_form in ('NON_FINANCE', 'SECURITIES') then IS12
            when form.company_form = 'INSURANCE' then IS12  
            when form.company_form = 'BANK' then IS40
            else null
        end as net_profit_from_operating,

        -- IS21 appears to map to net profit after tax based on partial matches
        IS21 as net_profit_after_tax,

        -- Securities-specific: IS152 (from matching-issues.md)
        case
            when form.company_form = 'SECURITIES' then IS152
            else null
        end as common_net_income,

        -- Bank-specific: IS26 "Chi phí lãi và các chi phí tương tự" (from matching-issues.md)
        case
            when form.company_form = 'BANK' then IS26
            else null
        end as interest_expense,

        -- Cash Flow (using metric_code from all_exact_matches.csv)
        -- CF19 (indicator_Insurance): Lưu chuyển tiền thuần từ hoạt động kinh doanh -> maps to item_code 32000
        CF19 as net_operating_cashflow,
        
        -- CF36 (indicator_Company, indicator_Securities): Cổ tức, lợi nhuận đã trả cho chủ sở hữu -> maps to item_code 33600
        -- Note: FiinPro may have both CF_600142 and CF_33600 that sum to total dividend
        -- Using CF36 which is the exact match for dividend payment
        0 - COALESCE(CF36, 0) as dividend

    from {{ source('fiinpro', 'stock_financial_quarterly_fiinpro') }} sfq
    inner join company_forms form
        on sfq.sec_cd = form.sec_cd
    where sfq.run_date = run_date
)

select
    fiscal_date,
    sec_cd,
    total_asset,
    owner_equity,
    liabilities,
    current_liabilities,
    longterm_liabilities,
    current_asset,
    long_term_asset,
    customer_loans,
    customer_deposit,
    net_sales,
    gross_profit,
    net_profit_from_operating,
    net_profit_after_tax,
    common_net_income,
    interest_expense,
    net_operating_cashflow,
    dividend
from stock_financial_quarterly
