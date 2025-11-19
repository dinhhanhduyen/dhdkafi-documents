---
title: "Smart Beta document"
---

# ALGO TRADE FACTORS

**Stock Selection Criteria:**

- Min Trade Value = min(Percent Trade Values In Latest Month)
- YOC3Y A = Avg(3yearsDividendsPaid / (SharesOutstanding × Avg(ClosePricesInOneMonth)))
- Revenue3YG = (NetRevenue(Year2) / NetRevenue(Year0)) − 1
- OCF3Y = 3YearAverageOperatingCashFlow
- PE = CurrentStockPrice (Close Price, not adj_close) / EarningsPerShare
- Debt3YG = (DebtYear2 / DebtYear0) − 1
- 3YAFCFOE = 3YearAverageFinancialCashFlow / ShareholdersEquity
- SE12QG = (ShareholdersEquity(QuarterTPlus12) / ShareholdersEquity(QuarterT)) − 1
- IPO3Y = 1, if IPO more than 3 years ago else 0
- PNL = (Latest Price / Open Price) − 1

# OPTIMAL PARAMETERS

## FILTER 1:

- −∞ ≤ Min Trade Value LM < ∞
- 0.0100 ≤ YOC3Y A < ∞
- −∞ ≤ Revenue3YG < ∞
- −∞ ≤ OCF3Y A < ∞
- 0.0000 ≤ PE < 15.0000
- −∞ ≤ Debt3YG < 0.0000
- −∞ ≤ 3Y AFCFOE < 0.1000
- −∞ ≤ SE12QG < 1.0000
- 1.0000 ≤ IPO3Y < ∞ (IPO_3Y=1)
- 0.0015 ≤ Min Trade Value < ∞

## FILTER 2:

- In criteria: All in
- Out criteria: −∞ ≤ PNL < −0.2000

> Trong đó:
> - YIELD_ON_CASH_3YA: Tỷ suất cổ tức tiền mặt thực trả trung bình 3 năm gần nhất;
> - REVENUE_3YG: Tỷ suất tăng/giảm doanh thu 3 năm gần nhất;
> - OPERATING_CASHFLOW_3YA: Dòng tiền hoạt động kinh doanh trung bình 3 năm gần nhất;
> - PE: Tỷ số giá trên thu nhập;
> - DEBT_3YG: Tỷ suất tăng/giảm nợ 3 năm gần nhất;
> - CFF_TO_SHAREHOLDER_EQUITY_RATIO_3YA: Trung bình Dòng tiền hoạt động tài chính 3 năm gần nhất trên Vốn chủ sở hữu;
> - SHAREHOLDER_EQUITY_12QG: Tỷ suất tăng/giảm Vốn chủ sở hữu 12 quý gần nhất;
> - LATEST_MONTH_MIN_PERCENT_TRADE_VALUE: Tỷ suất thanh khoản so với toàn thị trường thấp nhất trong 1 tháng gần nhất;
> - IPO_3Y: Đã IPO trên 3 năm chưa (0 = chưa đủ; 1 = đã đủ).

# CONSTRAINT

1. **Capital size:** 100.00M VND
2. **Number of stocks in the portfolio:** 5 - 10 stocks
3. **Target market:** All stocks listed on HSX, HNX
4. **Blacklist stocks:** ROS, FLC, HAI, GAB, ITA, DLG
5. **Decision-making schedule:**
    - Frequency: Monthly
    - Screening time: The first one is the previous trading date of the backtesting period's start date. Following ones are determined by the first one and rebalancing frequency.
6. **Periods:**
    - In-Sample: From 2021-01-01 to 2022-12-31
    - Out-of-Sample: From 2023-01-01 to 2023-12-31
7. **Weighting method:**
    - Equal-weighted / IndustryMrkCap-weighted

# ALGO TRADE PORTFOLIO:
