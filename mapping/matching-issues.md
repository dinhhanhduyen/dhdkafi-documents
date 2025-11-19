# Mapping Matching Issues

## Potential Duplicates

### cf_600142 vs cf_33600 - Both match CF36
Both match with CF36 "Cổ tức, lợi nhuận đã trả cho chủ sở hữu" (Dividends, profits paid to owners):
- **cf_600142**: "Tiền trả cổ tức" (Cash dividends paid)
- **cf_33600**: Similar dividend-related item
- **SQL Usage**: `0 - (cf_600142 + cf_33600) as dividend` (from tf__stock_financial_data.sql line 113)
- **Issue**: Both codes added together for total dividend calculation - need to clarify if CF36 should map to both or just one

## Unmatched Items - Operating Profit

### pnl_23110: Operating profit (non-financial/securities)
- **SQL Usage**: `when form.company_form in ('NON_FINANCE', 'SECURITIES') then pnl_23110`
- **Mapping Strategy**:
  - **NON_FINANCE**: Match to "Lãi/lỗ từ hoạt động kinh doanh" (Profit/loss from business operations)
  - **SECURITIES**: Match to "KẾT QUẢ HOẠT ĐỘNG" (Operating results)
- **Status**: Manual mapping required - different labels by company_form

### pnl_23800: Operating profit (insurance)
- **SQL Usage**: `when form.company_form = 'INSURANCE' then pnl_23800`
- **Mapping Strategy**:
  - **INSURANCE**: Match to IS 12 "Lợi nhuận thuần hoạt động kinh doanh bảo hiểm" (Net profit from insurance operations)
- **Status**: Manual mapping required

### pnl_88888: Operating profit (bank)
- **SQL Usage**: `when form.company_form = 'BANK' then pnl_88888`
- **Mapping Strategy**:
  - **BANK**: Match to IS 40 "LN thuần từ hoạt động kinh doanh trước CF dự phòng rủi ro tín dụng" (Net profit from operations before credit risk provisions)
- **Status**: Manual mapping required

### pnl_422100: Interest expense (bank)
- **SQL Usage**: Used in gross profit calculation for banks: `(pnl_421100 - pnl_422100) + (pnl_421200 - pnl_422200)`
- **Mapping Strategy**:
  - **BANK**: Match to IS 26 "Chi phí lãi và các chi phí tương tự" (Interest expense and similar costs)
- **Status**: Manual mapping required

### pnl_700074: Common net income (securities)
- **SQL Usage**: `pnl_700074 as common_net_income` (Net income attributable to equity holders)
- **Mapping Strategy**:
  - **SECURITIES**: Match to IS 152 (Common net income for securities firms)
- **Status**: Manual mapping required

### pnl_23000: Net profit after tax
- **SQL Usage**: `pnl_23000 as net_profit_after_tax` (Profit after tax - NPAT)
- **Mapping Strategy**:
  - Potentially match with IS 21 (Net profit after tax)
- **Status**: Verify mapping

## Unmatched Items with High Similarity

### CF36 → cf_600142
- **Source**: CF36 "Cổ tức, lợi nhuận đã trả cho chủ sở hữu" (Dividends, profits paid to owners)
- **Target**: cf_600142 "Tiền trả cổ tức" (Cash dividends paid)
- **Jaccard Similarity**: 0.2727 (3 common tokens: "cổ tức", "trả")
- **Status**: NOT in partial matches despite reasonable similarity
- **Why**: CF36 has exact match elsewhere OR cf_600142 not in top-5 candidates due to company_form filtering
