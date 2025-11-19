# Quantitative Trading Problems & Roadmap

This document outlines the key challenges and requirements across the quantitative trading pipeline, from backtesting to live trading implementation.

## A) Data Foundation

### Multi-Source Data Management
- **Data Sources:**
  - Thanh is using primary data provider
  - Linh is downloading her own data (?) via api, she needs sub-minute and tick data
- **Current Issues:**
  - Missing tick data coverage (when there is no volume)
  - No-trade ticks with zero volume → unfillable orders
  - Expected slippage of "few points" per trade >> that could be significant 
Thanh:
Problem 01:
Description: Nếu phiên hiện tại không có volume thì data sẽ không lưu giá trị OHLCV của phiên đó. Dẫn đến khi backtest, phiên hiện tại có signal nhưng không vào lệnh được ở phiên sau (do miss data).
Current solution:  Fill data bằng method forward và xem risk khi thực hiện giao dịch ở những thời điểm đó như risk của slippage.
 
Problem 02: Link data: `kf-data-prod.market_data_processed.futures_1min_bars`
Description: Cách đánh label cho data. Ví dụ như ở hình trên -> Câu hỏi là nến “09:00:58” sẽ được label là nến 09:00:00 hay 09:01:00.
Current solution: Quy định nến “09:00:xx” sẽ được label là nến “09:00:00”.
Note:   
Trong table trên, data từ tháng 05/2025 đến hiện tại -> đánh label chuẩn nhất.
Các data từ tháng 05/2025 trở về trước -> lấy từ nhiều nguồn khác nhau nên hơi loạn.
 
Problem 03:
Description: Xuất hiện các nến nằm ngoài phiên giao dịch trong thực tế, ví dụ (với timeframe=1min) xuất hiện các nến như 11:30, 14:30,..
Current solution:
Với thị trường phái sinh (1min): Chỉ giữ lại các nến được đánh label từ (9:00 -> 11:29) & (13:00 -> 14:29) và nến của phiên ATC 14:45
Với thị trường stock (1min): Chỉ giữ lại các nến được đánh label từ (9:00 -> 11:29) & (13:00 -> 14:29)
![alt text](image.png)

Problem04: 
Duplicated data ![alt text](image-1.png) (Linh)

### Data Platform Requirements
- **Current State vs. Needed:**
  - Assess existing data infrastructure >> missing tick data 

  - Identify gaps in data coverage [future, spot, ...] >> access bigquery to see the status
  - Market depth data (to be purchased)
  - Real-time vs. historical data access patterns >>> clarify the questions and have a meeting with Ngoc
  >> Data Handling: For real-time trading, aggregate higher timeframes (like 5m, 15m) from 1m bars to ensure continuous updating of indicators within each period—this avoids the lag seen if you wait for broker-provided aggregated bars.
  - precomputed tickers: should we precompute? 

## B) Codebase & Standards

### Code Standardization
- **GitHub Migration:**
  - Centralize all trading code repositories 
   follow coding standard, one repo for all, re-organize 
  - Establish version control standards 
  - Code review processes

### Architecture Framework
- **Initial Framework:** Start with Backtrader

🔬 Vectorbt → for tuning & research
Ultra-fast parameter sweeps, grid searches, ML signal training.
Lets you explore thousands of strategy variations in minutes.
Great for alpha discovery and stress-testing across assets/periods. >> Vectorbt will be used when we need heavy tuning parameters. 

⚙️ Backtrader → for near-live production >> this will be customized for live trading, quant researcher upload right format >> trade 
- decided on coding standard with Backtrader 
    - python version, currently use 3.12.8
    - install with pdm 
- explore live trading with Backtrader 
- Focus on mean reversion first

- i can think of 2: order target percent (realistically, buy or sell by x%), open order (buy/sell by % or n tickers or value), close order
Event-driven engine with realistic fills, slippage, commission.
Lets you simulate execution frictions before going live.
Bridges naturally into paper/live trading with broker APIs.
- **Live Trading Architecture:**
  - Design will drive overall standardization approach >> build backtesting with workflow to automatically run papertrade
  - Bridge between backtest and live execution environments >> signals from workflow? or deploy each bots separately 

- **Problem with customizing backtrader** 
- recording real time porfolio value when future vn30 1 month is availalbe 
>> we customize and have our own calculate_realtime_portfolio_value

## C) Research Workflow

### Automation & Validation
- **Tuning Process:**
  - Local automation first
  - Forward-running validation pipeline
- **Framework Decision:**
  - Evaluate: reuse existing backtest core vs. build new system
  - Consider maintenance and scalability implications

### Strategy Deployment Pipeline
- **Rolling Promotion Process:**
  - **Paper Trading:** 1-3 months initial validation
  - **Live Trading:** Rolling capital allocation
  - **Fast Track:** 2+2 months (paper + live)
  - **Standard Track:** 3+3 months maximum timeline

### Risk Management & Monitoring
- **Drawdown Controls:**
  - Strategy-specific drawdown limits
  - Strategy-type based risk parameters
- **Scaling Policies:**
  - Scale-down triggers and procedures
  - Scale-up criteria and implementation
- **Alpha Decay:**
  - Continuous performance monitoring
  - Early warning systems for strategy degradation
  - Retirement criteria and processes

---

## Implementation Priority

1. **Phase 1:** Data infrastructure and standardization
>> do it first with 1m, 5m, ... data (what we currently have). Backtesting with first be done with those 
2. **Phase 2:** Backtest framework setup and validation
>> ask Thank to help with backtrader long short. test with 1m data. standardize with (we have strategies/bots each with their own params, they will share libraries (utils, indicators))
3. **Phase 3:** Live trading architecture and risk controls
4. **Phase 4:** Automated research workflow and monitoring systems

## Key Success Metrics

- Data completeness and quality scores
- Backtest-to-live performance correlation
- Strategy deployment timeline adherence
- Risk-adjusted returns vs. drawdown targets
- Alpha decay early detection accuracy